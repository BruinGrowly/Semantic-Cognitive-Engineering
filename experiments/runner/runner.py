"""Offline runner for the SCE pilot.

This module deliberately stops at experiment bookkeeping.  It never calls a
model or a network service.  A researcher can render a trial, run it in an
existing assistant, and capture the assistant's response with the commands in
the adjacent README.
"""

from __future__ import annotations

import argparse
import datetime as _dt
import hashlib
import json
import math
import pathlib
import random
import re
import sys
from typing import Any, Iterable


SCHEMA_VERSION = "sce-runner-v0.2"
LEGACY_SCHEMA_VERSION = "sce-runner-v0.1"
DEFAULT_CONDITIONS = ("A", "B", "C", "D")
# Kept as a compatibility alias for callers that imported the v0.1 constant.
CONDITIONS = DEFAULT_CONDITIONS


def canonical_json(value: Any) -> str:
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"), allow_nan=False)


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def sha256_text(text: str) -> str:
    return sha256_bytes(text.encode("utf-8"))


def file_sha256(path: pathlib.Path) -> str:
    return sha256_bytes(path.read_bytes())


def parse_json(text: str) -> Any:
    def unique_fields(pairs):
        fields = dict(pairs)
        if len(fields) != len(pairs):
            raise ValueError("duplicate JSON object field")
        return fields

    def finite_float(value):
        number = float(value)
        if not math.isfinite(number):
            raise ValueError("non-finite JSON number")
        return number

    return json.loads(text, object_pairs_hook=unique_fields, parse_float=finite_float,
                      parse_constant=finite_float)


def load_json(path: pathlib.Path) -> Any:
    try:
        return parse_json(path.read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        raise ValueError(f"cannot read JSON {path}: {exc}") from exc


def write_json_once(path: pathlib.Path, value: Any) -> None:
    """Write an artifact once, refusing accidental replacement."""
    text = json.dumps(value, ensure_ascii=False, indent=2, allow_nan=False) + "\n"
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("x", encoding="utf-8", newline="\n") as output:
        output.write(text)


def _path_safe_id(value):
    return isinstance(value, str) and re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_.-]*", value) is not None


def _tasks(value: Any) -> list[dict[str, Any]]:
    if not isinstance(value, dict) or not isinstance(value.get("tasks"), list):
        raise ValueError("tasks JSON must contain a tasks list")
    result = []
    seen: set[str] = set()
    for item in value["tasks"]:
        if not isinstance(item, dict) or not isinstance(item.get("id"), str):
            raise ValueError("each task needs a string id")
        task_id = item["id"]
        if not _path_safe_id(task_id):
            raise ValueError("task ID is not a portable filename component")
        if task_id in seen:
            raise ValueError(f"duplicate task id: {task_id}")
        if not isinstance(item.get("prompt"), str) or not item["prompt"].strip():
            raise ValueError(f"task {task_id} needs a non-empty prompt")
        if not isinstance(item.get("domain"), str) or not item["domain"].strip():
            raise ValueError(f"task {task_id} needs a domain")
        seen.add(task_id)
        result.append({"id": task_id, "domain": item["domain"], "prompt": item["prompt"]})
    return result


def _config(value: Any) -> dict[str, Any]:
    if not isinstance(value, dict) or not isinstance(value.get("version"), str):
        raise ValueError("configuration needs a string version")
    conditions = value.get("conditions")
    if not isinstance(conditions, dict) or not conditions:
        raise ValueError("configuration conditions must be a non-empty object")
    condition_names = tuple(conditions)
    if not all(_path_safe_id(name) for name in condition_names):
        raise ValueError("condition ID is not a portable filename component")
    if not isinstance(value.get("common"), str):
        raise ValueError("configuration needs a common string")
    if any(not isinstance(name, str) or not name.strip() for name in condition_names):
        raise ValueError("each condition name needs a non-empty string")
    if any(not isinstance(conditions[name], str) or not conditions[name].strip() for name in condition_names):
        raise ValueError("each condition needs a non-empty string")
    return {"version": value["version"], "conditions": conditions, "condition_names": condition_names, "common": value["common"]}


def render_prompt(task: dict[str, Any], config: dict[str, Any], condition: str) -> str:
    if condition not in config.get("conditions", {}):
        raise ValueError(f"unknown condition {condition}")
    return (
        f"{config['common'].rstrip()}\n\n"
        f"Working instructions\n{config['conditions'][condition].rstrip()}\n\n"
        f"Problem\n{task['prompt'].rstrip()}\n\n"
        "Return one JSON object with an `answer` field and an `explanation` string. "
        "Do not add markdown fences."
    )


def check_render_binding(
    plan: dict[str, Any], tasks_path: pathlib.Path, config_path: pathlib.Path,
    task: dict[str, Any], condition: str,
) -> None:
    """Ensure a prompt was rendered from the exact files used to freeze plan."""
    _check_file_binding(plan, tasks_path, config_path)
    digest = sha256_text(render_prompt(task, _config(load_json(config_path)), condition))
    matches = [trial for trial in plan.get("trials", []) if trial.get("task_id") == task["id"] and trial.get("condition") == condition]
    if not matches:
        raise ValueError(f"task/condition is absent from plan: {task['id']} / {condition}")
    if any(trial.get("prompt_sha256") != digest for trial in matches):
        raise ValueError("rendered prompt does not match the frozen plan digest")


def make_plan(
    tasks_path: pathlib.Path,
    config_path: pathlib.Path,
    seed: int,
    repetitions: int = 2,
    rubric_path: pathlib.Path | None = None,
) -> dict[str, Any]:
    tasks_value = load_json(tasks_path)
    config_value = load_json(config_path)
    tasks = _tasks(tasks_value)
    config = _config(config_value)
    if repetitions < 1:
        raise ValueError("repetitions must be positive")
    trials: list[dict[str, Any]] = []
    for task in tasks:
        for condition in config["condition_names"]:
            for repetition in range(1, repetitions + 1):
                rendered = render_prompt(task, config, condition)
                trials.append({
                    "trial_id": f"{task['id']}__{condition}__r{repetition}",
                    "task_id": task["id"],
                    "domain": task["domain"],
                    "condition": condition,
                    "repetition": repetition,
                    "prompt_sha256": sha256_text(rendered),
                    "prompt_chars": len(rendered),
                })
    random.Random(seed).shuffle(trials)
    result = {
        "schema_version": SCHEMA_VERSION,
        "config_version": config["version"],
        "condition_names": list(config["condition_names"]),
        "seed": seed,
        "repetitions": repetitions,
        "task_count": len(tasks),
        "trial_count": len(trials),
        "tasks_sha256": file_sha256(tasks_path),
        "config_sha256": file_sha256(config_path),
        "rubric_sha256": file_sha256(rubric_path) if rubric_path else None,
        "trials": trials,
    }
    result["plan_sha256"] = _plan_digest(result)
    return result


def _plan_digest(plan: dict[str, Any]) -> str:
    """Hash the frozen plan without its self-referential digest field."""
    body = {key: value for key, value in plan.items() if key != "plan_sha256"}
    return sha256_text(canonical_json(body))


def _plan_fingerprint(plan: dict[str, Any]) -> str:
    declared = plan.get("plan_sha256")
    if isinstance(declared, str) and declared:
        if declared != _plan_digest(plan):
            raise ValueError("frozen plan digest does not match its contents")
        return declared
    if plan.get("schema_version") == LEGACY_SCHEMA_VERSION:
        # v0.1 plans had no self-digest. Their task, config and rubric hashes
        # still bind the files used to render and score them.
        return "legacy:" + _plan_digest(plan)
    raise ValueError("plan has no digest and is not a supported legacy v0.1 plan")


def _condition_names(plan: dict[str, Any]) -> tuple[str, ...]:
    names = plan.get("condition_names")
    if isinstance(names, list) and names and all(isinstance(name, str) and name for name in names):
        if len(set(names)) != len(names):
            raise ValueError("plan has duplicate condition names")
        return tuple(names)
    return DEFAULT_CONDITIONS


def index_plan(plan: dict[str, Any]) -> dict[str, dict[str, Any]]:
    trials = plan.get("trials")
    if not isinstance(trials, list):
        raise ValueError("plan needs a trials list")
    indexed = {}
    for trial in trials:
        if not isinstance(trial, dict) or not _path_safe_id(trial.get("trial_id")):
            raise ValueError("invalid trial in plan")
        if trial["trial_id"] in indexed:
            raise ValueError(f"duplicate trial id: {trial['trial_id']}")
        indexed[trial["trial_id"]] = trial
    return indexed


def _rubric(value: Any) -> dict[str, Any]:
    if not isinstance(value, dict) or not isinstance(value.get("tasks"), dict):
        raise ValueError("rubric JSON must contain a tasks object")
    return value


def _load_rubric(value: pathlib.Path | dict[str, Any]) -> dict[str, Any]:
    return _rubric(load_json(value) if isinstance(value, pathlib.Path) else value)


def _exact_json(actual: Any, expected: Any) -> bool:
    """Compare JSON values without Python's bool-is-an-int coercion."""
    if type(actual) is not type(expected):
        return False
    if isinstance(actual, dict):
        return set(actual) == set(expected) and all(_exact_json(actual[key], expected[key]) for key in actual)
    if isinstance(actual, list):
        return len(actual) == len(expected) and all(_exact_json(a, e) for a, e in zip(actual, expected))
    return actual == expected


def _check_file_binding(plan: dict[str, Any], tasks_path: pathlib.Path, config_path: pathlib.Path) -> None:
    _plan_fingerprint(plan)
    if plan.get("tasks_sha256") != file_sha256(tasks_path):
        raise ValueError("tasks file does not match the frozen plan digest")
    if plan.get("config_sha256") != file_sha256(config_path):
        raise ValueError("configuration file does not match the frozen plan digest")


def _check_rubric_binding(plan: dict[str, Any], rubric_path: pathlib.Path) -> None:
    expected = plan.get("rubric_sha256")
    if expected and expected != file_sha256(rubric_path):
        raise ValueError("rubric file does not match the frozen plan digest")


def _utc_now() -> str:
    return _dt.datetime.now(_dt.timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")


def capture_record(
    plan: dict[str, Any], trial_id: str, config: dict[str, Any], response_text: str,
    metadata: dict[str, Any], output_dir: pathlib.Path,
    submitted_prompt_bytes: bytes | None = None,
) -> pathlib.Path:
    plan_fingerprint = _plan_fingerprint(plan)
    trials = index_plan(plan)
    if trial_id not in trials:
        raise ValueError(f"trial is absent from plan: {trial_id}")
    trial = trials[trial_id]
    # The plan's prompt digest binds the captured session to the rendered input.
    rendered_prompt_hash = trial.get("prompt_sha256")
    if not isinstance(rendered_prompt_hash, str):
        raise ValueError("trial has no prompt_sha256")
    try:
        parsed = parse_json(response_text)
        parse_error = None
    except ValueError as exc:
        parsed = None
        parse_error = str(exc)
    envelope = {
        "schema_version": SCHEMA_VERSION,
        "trial": trial,
        "plan": {
            "plan_sha256": plan_fingerprint,
            "seed": plan.get("seed"),
            "config_version": plan.get("config_version"),
            "tasks_sha256": plan.get("tasks_sha256"),
            "config_sha256": plan.get("config_sha256"),
        },
        "input": {
            "planned_prompt_sha256": rendered_prompt_hash,
            "submitted_prompt_sha256": sha256_bytes(submitted_prompt_bytes) if submitted_prompt_bytes is not None else None,
            "submitted_prompt_status": (
                "unknown" if submitted_prompt_bytes is None else
                "match" if sha256_bytes(submitted_prompt_bytes) == rendered_prompt_hash else "mismatch"
            ),
        },
        "response": {"raw_text": response_text, "parsed_json": parsed, "parse_error": parse_error},
        "metadata": {
            "model": metadata.get("model", "unknown"),
            "model_version": metadata.get("model_version", "unknown"),
            "session_id": metadata.get("session_id", "unknown"),
            "tools": metadata.get("tools", []),
            "input_tokens": metadata.get("input_tokens"),
            "output_tokens": metadata.get("output_tokens"),
            "reasoning_tokens": metadata.get("reasoning_tokens"),
            "elapsed_seconds": metadata.get("elapsed_seconds"),
            "budget": metadata.get("budget"),
            "failure": metadata.get("failure"),
            "captured_utc": metadata.get("captured_utc", _utc_now()),
        },
    }
    body_hash = sha256_text(canonical_json(envelope))
    envelope["integrity"] = {"record_sha256": body_hash}
    path = output_dir / f"{trial_id}.json"
    write_json_once(path, envelope)
    return path


def _validate_record_against_plan(record: dict[str, Any], plan: dict[str, Any]) -> None:
    for section in ("trial", "plan", "input", "response", "metadata", "integrity"):
        if not isinstance(record.get(section), dict):
            raise ValueError(f"record is missing object section {section}")
    trial_id = record.get("trial", {}).get("trial_id")
    body = {key: value for key, value in record.items() if key != "integrity"}
    if record.get("integrity", {}).get("record_sha256") != sha256_text(canonical_json(body)):
        raise ValueError(f"record content digest mismatch: {trial_id}")
    expected = index_plan(plan).get(trial_id)
    if expected is None or record.get("trial") != expected:
        raise ValueError(f"record trial is not the frozen plan trial: {trial_id}")
    record_plan = record.get("plan", {})
    expected_fingerprint = _plan_fingerprint(plan)
    record_fingerprint = record_plan.get("plan_sha256")
    if record_fingerprint is None and plan.get("schema_version") == LEGACY_SCHEMA_VERSION:
        legacy_fields = ("seed", "config_version", "tasks_sha256", "config_sha256")
        if any(record_plan.get(field) != plan.get(field) for field in legacy_fields):
            raise ValueError(f"legacy record plan does not match the frozen plan: {trial_id}")
    elif record_fingerprint != expected_fingerprint:
        raise ValueError(f"record plan does not match the frozen plan: {trial_id}")
    input_record = record.get("input", {})
    planned_hash = input_record.get("planned_prompt_sha256", input_record.get("prompt_sha256"))
    if planned_hash != expected.get("prompt_sha256"):
        raise ValueError(f"record prompt digest does not match the frozen plan: {trial_id}")
    submitted_status = input_record.get("submitted_prompt_status", "unknown")
    submitted_hash = input_record.get("submitted_prompt_sha256")
    if submitted_status != "unknown" and (
        not isinstance(submitted_hash, str) or re.fullmatch(r"[0-9a-f]{64}", submitted_hash) is None
    ):
        raise ValueError(f"submitted prompt digest is missing or invalid: {trial_id}")
    if submitted_status == "unknown" and submitted_hash is not None:
        raise ValueError(f"unknown submitted prompt has a digest: {trial_id}")
    if submitted_status == "match" and submitted_hash != expected.get("prompt_sha256"):
        raise ValueError(f"submitted prompt status/hash is inconsistent: {trial_id}")
    if submitted_status == "mismatch" and submitted_hash == expected.get("prompt_sha256"):
        raise ValueError(f"submitted prompt mismatch/hash is inconsistent: {trial_id}")
    if submitted_status not in {"unknown", "match", "mismatch"}:
        raise ValueError(f"unknown submitted prompt status: {trial_id}")
    response = record["response"]
    raw = response.get("raw_text")
    if not isinstance(raw, str):
        raise ValueError(f"record has no raw response text: {trial_id}")
    try:
        parsed = parse_json(raw)
    except ValueError:
        if not response.get("parse_error") or response.get("parsed_json") is not None:
            raise ValueError(f"parsed response disagrees with raw text: {trial_id}") from None
    else:
        if response.get("parse_error") is not None or not _exact_json(parsed, response.get("parsed_json")):
            raise ValueError(f"parsed response disagrees with raw text: {trial_id}")


def score_response(record: dict[str, Any], rubric: dict[str, Any]) -> dict[str, Any]:
    task_id = record["trial"]["task_id"]
    spec = rubric.get("tasks", {}).get(task_id)
    if not isinstance(spec, dict):
        return {"status": "unrubricized", "exact_pass": None, "criteria": []}
    parsed = record.get("response", {}).get("parsed_json")
    answer = parsed.get("answer") if isinstance(parsed, dict) else None
    expected = spec.get("expected", {})
    fields: dict[str, bool] = {}
    if not isinstance(expected, dict):
        raise ValueError(f"expected for {task_id} must be an object")
    for field, expected_value in expected.items():
        fields[field] = isinstance(answer, dict) and field in answer and _exact_json(answer[field], expected_value)
    response = record.get("response", {})
    metadata = record.get("metadata", {})
    contract_valid = (
        isinstance(parsed, dict)
        and set(parsed) == {"answer", "explanation"}
        and isinstance(answer, dict)
        and isinstance(parsed.get("explanation"), str)
        and response.get("parse_error") is None
    )
    if metadata.get("failure"):
        contract_valid = False
    exact_pass = bool(fields) and all(fields.values()) and contract_valid
    if not expected:
        exact_pass = None
    return {
        "status": "scored" if exact_pass is not None else "manual_review",
        "exact_pass": exact_pass,
        "fields": fields,
        "contract_valid": contract_valid,
        "criteria": spec.get("criteria", []),
    }


def _collect_records(
    records_dir: pathlib.Path,
    plan: dict[str, Any],
    strict: bool = True,
) -> tuple[dict[str, dict[str, Any]], dict[str, Any]]:
    """Load and validate one record set against one frozen plan.

    A summary retains audit findings so missing, duplicate, unexpected and
    malformed records cannot disappear into a dictionary overwrite. Scoring
    and blinded review use strict mode and stop before producing an artifact.
    """
    expected = index_plan(plan)
    rows: dict[str, dict[str, Any]] = {}
    duplicate_trial_ids: dict[str, list[str]] = {}
    duplicate_ids: set[str] = set()
    mismatched_ids: set[str] = set()
    seen_trial_ids: set[str] = set()
    unexpected_records: list[str] = []
    filename_mismatches: list[str] = []
    malformed_records: list[str] = []
    invalid_records: dict[str, str] = {}
    for path in sorted(records_dir.glob("*.json")):
        try:
            record = load_json(path)
        except ValueError as exc:
            malformed_records.append(path.name)
            invalid_records[path.name] = str(exc)
            continue
        trial = record.get("trial") if isinstance(record, dict) else None
        trial_id = trial.get("trial_id") if isinstance(trial, dict) else None
        if not isinstance(trial_id, str):
            unexpected_records.append(path.name)
            invalid_records[path.name] = "record has no string trial id"
            continue
        if path.stem != trial_id:
            filename_mismatches.append(path.name)
            mismatched_ids.add(trial_id)
        if trial_id not in expected:
            unexpected_records.append(path.name)
            continue
        if trial_id in seen_trial_ids:
            duplicate_trial_ids.setdefault(trial_id, []).append(path.name)
            duplicate_ids.add(trial_id)
            try:
                _validate_record_against_plan(record, plan)
            except ValueError as exc:
                invalid_records[path.name] = str(exc)
            continue
        seen_trial_ids.add(trial_id)
        try:
            _validate_record_against_plan(record, plan)
        except ValueError as exc:
            invalid_records[path.name] = str(exc)
            continue
        if trial_id in rows:
            duplicate_trial_ids.setdefault(trial_id, []).append(path.name)
            duplicate_ids.add(trial_id)
            continue
        rows[trial_id] = record
    quarantined_ids = duplicate_ids | mismatched_ids
    for trial_id in quarantined_ids:
        rows.pop(trial_id, None)
    audit = {
        "expected_trials": len(expected),
        "valid_records": len(rows),
        "duplicate_trial_ids": duplicate_trial_ids,
        "unexpected_records": sorted(unexpected_records),
        "filename_mismatches": sorted(filename_mismatches),
        "malformed_records": sorted(malformed_records),
        "invalid_records": invalid_records,
        "quarantined_trial_ids": sorted(quarantined_ids),
    }
    issues = [key for key in ("duplicate_trial_ids", "unexpected_records", "filename_mismatches", "malformed_records", "invalid_records") if audit[key]]
    if strict and issues:
        details = "; ".join(f"{key}={audit[key]}" for key in issues)
        raise ValueError(f"record set failed frozen-plan validation: {details}")
    return rows, audit


def score_records(records_dir: pathlib.Path, rubric_path: pathlib.Path, plan: dict[str, Any] | None = None) -> list[dict[str, Any]]:
    rubric = _load_rubric(rubric_path)
    if plan is not None:
        _check_rubric_binding(plan, rubric_path)
        rows, _ = _collect_records(records_dir, plan, strict=True)
        paths_and_records = [(records_dir / f"{trial_id}.json", record) for trial_id, record in sorted(rows.items())]
    else:
        paths_and_records = [(path, load_json(path)) for path in sorted(records_dir.glob("*.json"))]
    result = []
    for _, record in paths_and_records:
        result.append({"trial_id": record["trial"]["trial_id"], "score": score_response(record, rubric)})
    return result


def _ordered_record_paths(records_dir: pathlib.Path) -> list[pathlib.Path]:
    paths = list(records_dir.glob("*.json"))
    return sorted(paths, key=lambda path: sha256_text(canonical_json(load_json(path))))


def assignment_commitment(trial: dict[str, Any], record_digest: str) -> str:
    fields = [trial[key] for key in ("trial_id", "task_id", "condition", "repetition")]
    return sha256_text(canonical_json(fields + [record_digest]))


def blind_review(records_dir: pathlib.Path, rubric_path: pathlib.Path | dict[str, Any], plan: dict[str, Any] | None = None) -> list[dict[str, Any]]:
    rubric = _load_rubric(rubric_path)
    if plan is not None and isinstance(rubric_path, pathlib.Path):
        _check_rubric_binding(plan, rubric_path)
        _collect_records(records_dir, plan, strict=True)
        paths = _ordered_record_paths(records_dir)
    else:
        paths = _ordered_record_paths(records_dir)
    result = []
    for index, path in enumerate(paths, start=1):
        record = load_json(path)
        if plan is not None:
            _validate_record_against_plan(record, plan)
        task_id = record["trial"]["task_id"]
        spec = rubric.get("tasks", {}).get(task_id, {})
        response = record.get("response", {})
        review = {
            "review_id": f"review-{index:04d}",
            "task_id": task_id,
            "domain": record["trial"].get("domain"),
            "response": response.get("parsed_json"),
            "raw_text": response.get("raw_text", ""),
            "parse_error": response.get("parse_error"),
            "criteria": spec.get("criteria", []),
            "assignment_commitment": assignment_commitment(
                record["trial"], record["integrity"]["record_sha256"]
            ),
        }
        result.append(review)
    return result


def unblind_review(records_dir: pathlib.Path, plan: dict[str, Any] | None = None) -> list[dict[str, Any]]:
    """Export the condition mapping only through an explicit opt-in command."""
    paths = _ordered_record_paths(records_dir)
    if plan is not None:
        _collect_records(records_dir, plan, strict=True)
    result = []
    for index, path in enumerate(paths, start=1):
        record = load_json(path)
        trial = record["trial"]
        result.append({
            "review_id": f"review-{index:04d}",
            "trial_id": trial["trial_id"],
            "task_id": trial["task_id"],
            "condition": trial["condition"],
            "repetition": trial.get("repetition"),
            "source_record_sha256": record["integrity"]["record_sha256"],
        })
    return result


def summarize(plan: dict[str, Any], records_dir: pathlib.Path, rubric_path: pathlib.Path | dict[str, Any] | None) -> dict[str, Any]:
    rubric = _load_rubric(rubric_path) if rubric_path else {"tasks": {}}
    if isinstance(rubric_path, pathlib.Path):
        _check_rubric_binding(plan, rubric_path)
    plan_fingerprint = _plan_fingerprint(plan)
    expected = index_plan(plan)
    rows, record_audit = _collect_records(records_dir, plan, strict=False)
    condition_names = _condition_names(plan)
    by_condition: dict[str, dict[str, Any]] = {c: {"planned": 0, "captured": 0, "missing": 0, "failures": 0, "parse_errors": 0, "exact_passes": 0, "scored": 0, "contract_valid": 0, "prompt_chars": 0, "input_tokens": None, "output_tokens": None, "reasoning_tokens": None, "elapsed_seconds": None, "unknown_resource_values": 0, "resource_measurements": {}, "uncontrolled_submissions": 0} for c in condition_names}
    for trial in expected.values():
        by_condition[trial["condition"]]["planned"] += 1
        record = rows.get(trial["trial_id"])
        if record is None:
            by_condition[trial["condition"]]["missing"] += 1
            continue
        stats = by_condition[trial["condition"]]
        stats["captured"] += 1
        stats["prompt_chars"] += int(trial.get("prompt_chars", 0))
        response = record.get("response", {})
        metadata = record.get("metadata", {})
        if response.get("parse_error"):
            stats["parse_errors"] += 1
        if metadata.get("failure"):
            stats["failures"] += 1
        for key in ("input_tokens", "output_tokens", "reasoning_tokens"):
            measurement = stats["resource_measurements"].setdefault(key, {"known": 0, "unknown": 0})
            if isinstance(metadata.get(key), int) and not isinstance(metadata.get(key), bool):
                stats[key] = (stats[key] or 0) + metadata[key]
                measurement["known"] += 1
            else:
                stats["unknown_resource_values"] += 1
                measurement["unknown"] += 1
        elapsed_measurement = stats["resource_measurements"].setdefault("elapsed_seconds", {"known": 0, "unknown": 0})
        if isinstance(metadata.get("elapsed_seconds"), (int, float)) and not isinstance(metadata.get("elapsed_seconds"), bool):
            stats["elapsed_seconds"] = (stats["elapsed_seconds"] or 0) + metadata["elapsed_seconds"]
            elapsed_measurement["known"] += 1
        else:
            stats["unknown_resource_values"] += 1
            elapsed_measurement["unknown"] += 1
        score = score_response(record, rubric)
        submission_status = record.get("input", {}).get("submitted_prompt_status", "unknown")
        if submission_status != "match":
            stats["uncontrolled_submissions"] += 1
        if score.get("exact_pass") is not None:
            stats["scored"] += 1
            stats["contract_valid"] += int(score["contract_valid"])
            stats["exact_passes"] += int(bool(score["exact_pass"]))
    # A session ID should identify one independent assistant session. Reuse is
    # reported so it cannot silently masquerade as independent replication.
    session_trials: dict[str, list[str]] = {}
    model_versions: set[tuple[str, str]] = set()
    tools_sets: set[str] = set()
    submitted_prompt_statuses: dict[str, int] = {}
    for record in rows.values():
        metadata = record.get("metadata", {})
        session_id = metadata.get("session_id")
        if isinstance(session_id, str) and session_id and session_id != "unknown":
            session_trials.setdefault(session_id, []).append(record["trial"]["trial_id"])
        model_versions.add((str(metadata.get("model", "unknown")), str(metadata.get("model_version", "unknown"))))
        tools_sets.add(canonical_json(metadata.get("tools", [])))
        status = record.get("input", {}).get("submitted_prompt_status", "unknown")
        submitted_prompt_statuses[status] = submitted_prompt_statuses.get(status, 0) + 1
    duplicates = {sid: tids for sid, tids in session_trials.items() if len(tids) > 1}

    by_key = {(trial.get("task_id"), trial.get("repetition"), trial.get("condition")): trial for trial in expected.values()}
    pair_specs = [("B", "D", "D_vs_B")] if "B" in condition_names and "D" in condition_names else []
    pair_specs += [("O", "R", "R_vs_O")] if "O" in condition_names and "R" in condition_names else []
    pair_specs += [("H", "R", "R_vs_H"), ("V", "R", "R_vs_V"), ("B", "R", "R_vs_B")]
    pair_specs = [spec for spec in pair_specs if spec[0] in condition_names and spec[1] in condition_names]
    pair_comparisons = {}
    for left_condition, right_condition, label in pair_specs:
        pair_rows = []
        pair_counts = {"wins": 0, "ties": 0, "losses": 0, "missing": 0, "both_contract_valid": 0}
        for task_id, repetition in sorted({(trial.get("task_id"), trial.get("repetition")) for trial in expected.values()}):
            left_trial = by_key.get((task_id, repetition, left_condition))
            right_trial = by_key.get((task_id, repetition, right_condition))
            if left_trial is None or right_trial is None:
                continue
            left_record = rows.get(left_trial["trial_id"])
            right_record = rows.get(right_trial["trial_id"])
            left_result = score_response(left_record, rubric) if left_record and left_record["input"].get("submitted_prompt_status") == "match" else {}
            right_result = score_response(right_record, rubric) if right_record and right_record["input"].get("submitted_prompt_status") == "match" else {}
            left_score = left_result.get("exact_pass")
            right_score = right_result.get("exact_pass")
            both_valid = bool(left_result.get("contract_valid") and right_result.get("contract_valid"))
            pair_counts["both_contract_valid"] += int(both_valid)
            if not isinstance(left_score, bool) or not isinstance(right_score, bool):
                outcome = "missing"
                pair_counts["missing"] += 1
            elif right_score and not left_score:
                outcome = "win"
                pair_counts["wins"] += 1
            elif right_score == left_score:
                outcome = "tie"
                pair_counts["ties"] += 1
            else:
                outcome = "loss"
                pair_counts["losses"] += 1
            pair_rows.append({"task_id": task_id, "repetition": repetition, "outcome": outcome,
                              "both_contract_valid": both_valid})
        pair_comparisons[label] = pair_counts | {"left": left_condition, "right": right_condition, "pairs": pair_rows}
    return {
        "schema_version": SCHEMA_VERSION,
        "plan_sha256": plan_fingerprint,
        "planned_trials": len(expected),
        "conditions": by_condition,
        "record_audit": record_audit,
        "metadata_checks": {
            "duplicate_session_ids": duplicates,
            "mixed_model_metadata": len(model_versions) > 1,
            "model_versions": [{"model": model, "model_version": version} for model, version in sorted(model_versions)],
            "mixed_tools_metadata": len(tools_sets) > 1,
            "tools_variants": [json.loads(value) for value in sorted(tools_sets)],
            "submitted_prompt_statuses": submitted_prompt_statuses,
        },
        "paired_comparison": pair_comparisons,
    }


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Offline SCE experiment bookkeeping")
    sub = parser.add_subparsers(dest="command", required=True)
    p = sub.add_parser("plan", help="create a frozen randomized plan")
    p.add_argument("--tasks", type=pathlib.Path, required=True)
    p.add_argument("--config", type=pathlib.Path, required=True)
    p.add_argument("--seed", type=int, required=True)
    p.add_argument("--repetitions", type=int, default=2)
    p.add_argument("--rubric", type=pathlib.Path)
    p.add_argument("--output", type=pathlib.Path, required=True)
    p = sub.add_parser("render", help="render one task and selected condition")
    p.add_argument("--tasks", type=pathlib.Path, required=True)
    p.add_argument("--config", type=pathlib.Path, required=True)
    p.add_argument("--task-id", required=True)
    p.add_argument("--condition", required=True)
    p.add_argument("--plan", type=pathlib.Path, help="frozen plan used to verify task/config digests")
    p.add_argument("--output", type=pathlib.Path)
    p = sub.add_parser("capture", help="capture one manually obtained response")
    p.add_argument("--plan", type=pathlib.Path, required=True)
    p.add_argument("--trial-id", required=True)
    p.add_argument("--response-file", type=pathlib.Path, required=True)
    p.add_argument("--submitted-prompt-file", type=pathlib.Path, help="exact UTF-8 bytes submitted to the assistant")
    p.add_argument("--output-dir", type=pathlib.Path, required=True)
    p.add_argument("--model", default="unknown")
    p.add_argument("--model-version", default="unknown")
    p.add_argument("--session-id", default="unknown")
    p.add_argument("--tools", default="[]", help="JSON list describing tools available")
    p.add_argument("--input-tokens", type=int)
    p.add_argument("--output-tokens", type=int)
    p.add_argument("--reasoning-tokens", type=int)
    p.add_argument("--elapsed-seconds", type=float)
    p.add_argument("--budget", type=int)
    p.add_argument("--failure")
    p = sub.add_parser("score", help="score exact expected fields offline")
    p.add_argument("--records-dir", type=pathlib.Path, required=True)
    p.add_argument("--plan", type=pathlib.Path, required=True)
    p.add_argument("--rubric", type=pathlib.Path, required=True)
    p.add_argument("--output", type=pathlib.Path, required=True)
    p = sub.add_parser("blind-review", help="export responses without condition labels")
    p.add_argument("--records-dir", type=pathlib.Path, required=True)
    p.add_argument("--plan", type=pathlib.Path, required=True)
    p.add_argument("--rubric", type=pathlib.Path, required=True)
    p.add_argument("--output", type=pathlib.Path, required=True)
    p = sub.add_parser("unblind", help="deliberately export review IDs with condition labels")
    p.add_argument("--records-dir", type=pathlib.Path, required=True)
    p.add_argument("--plan", type=pathlib.Path, required=True)
    p.add_argument("--output", type=pathlib.Path, required=True)
    p = sub.add_parser("summarize", help="summarize captured, missing and failed trials")
    p.add_argument("--plan", type=pathlib.Path, required=True)
    p.add_argument("--records-dir", type=pathlib.Path, required=True)
    p.add_argument("--rubric", type=pathlib.Path)
    p.add_argument("--output", type=pathlib.Path, required=True)
    return parser


def main(argv: Iterable[str] | None = None) -> int:
    args = _parser().parse_args(list(argv) if argv is not None else None)
    try:
        if args.command == "plan":
            write_json_once(args.output, make_plan(args.tasks, args.config, args.seed, args.repetitions, args.rubric))
        elif args.command == "render":
            tasks = _tasks(load_json(args.tasks))
            config = _config(load_json(args.config))
            if args.condition not in config["condition_names"]:
                raise ValueError(f"unknown condition {args.condition}")
            task = next((task for task in tasks if task["id"] == args.task_id), None)
            if task is None:
                raise ValueError(f"task is absent from tasks file: {args.task_id}")
            if args.plan:
                check_render_binding(load_json(args.plan), args.tasks, args.config, task, args.condition)
            prompt = render_prompt(task, config, args.condition)
            if args.output:
                write_json_once(args.output, {"task_id": args.task_id, "condition": args.condition, "prompt": prompt, "prompt_sha256": sha256_text(prompt)})
            else:
                print(prompt)
        elif args.command == "capture":
            plan = load_json(args.plan)
            config = {"version": plan.get("config_version"), "conditions": {}, "common": ""}
            try:
                tools = json.loads(args.tools)
            except json.JSONDecodeError as exc:
                raise ValueError("--tools must be valid JSON") from exc
            metadata = vars(args) | {"tools": tools}
            response_text = args.response_file.read_bytes().decode("utf-8")
            submitted_prompt_bytes = args.submitted_prompt_file.read_bytes() if args.submitted_prompt_file else None
            capture_record(plan, args.trial_id, config, response_text, metadata, args.output_dir, submitted_prompt_bytes)
        elif args.command == "score":
            plan = load_json(args.plan)
            write_json_once(args.output, {"schema_version": SCHEMA_VERSION, "plan_sha256": _plan_fingerprint(plan), "records": score_records(args.records_dir, args.rubric, plan)})
        elif args.command == "blind-review":
            plan = load_json(args.plan)
            reviews = blind_review(args.records_dir, args.rubric, plan)
            write_json_once(args.output, {
                "schema_version": SCHEMA_VERSION,
                "plan_sha256": _plan_fingerprint(plan),
                "snapshot_sha256": sha256_text(canonical_json(reviews)),
                "reviews": reviews,
            })
        elif args.command == "unblind":
            plan = load_json(args.plan)
            mapping = unblind_review(args.records_dir, plan)
            write_json_once(args.output, {
                "schema_version": SCHEMA_VERSION,
                "plan_sha256": _plan_fingerprint(plan),
                "snapshot_sha256": sha256_text(canonical_json(mapping)),
                "mapping": mapping,
            })
        elif args.command == "summarize":
            plan = load_json(args.plan)
            write_json_once(args.output, summarize(plan, args.records_dir, args.rubric))
        return 0
    except (OSError, ValueError, FileExistsError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
