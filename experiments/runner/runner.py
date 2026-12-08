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
import pathlib
import random
import sys
from typing import Any, Iterable


SCHEMA_VERSION = "sce-runner-v0.1"
CONDITIONS = ("A", "B", "C", "D")


def canonical_json(value: Any) -> str:
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"))


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def sha256_text(text: str) -> str:
    return sha256_bytes(text.encode("utf-8"))


def file_sha256(path: pathlib.Path) -> str:
    return sha256_bytes(path.read_bytes())


def load_json(path: pathlib.Path) -> Any:
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise ValueError(f"cannot read JSON {path}: {exc}") from exc


def write_json_once(path: pathlib.Path, value: Any) -> None:
    """Write an artifact once, refusing accidental replacement."""
    if path.exists():
        raise FileExistsError(f"refusing to replace existing artifact: {path}")
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def _tasks(value: Any) -> list[dict[str, Any]]:
    if not isinstance(value, dict) or not isinstance(value.get("tasks"), list):
        raise ValueError("tasks JSON must contain a tasks list")
    result = []
    seen: set[str] = set()
    for item in value["tasks"]:
        if not isinstance(item, dict) or not isinstance(item.get("id"), str):
            raise ValueError("each task needs a string id")
        task_id = item["id"]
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
    if not isinstance(conditions, dict) or set(conditions) != set(CONDITIONS):
        raise ValueError("configuration conditions must contain exactly A, B, C and D")
    if not isinstance(value.get("common"), str):
        raise ValueError("configuration needs a common string")
    if any(not isinstance(conditions[c], str) or not conditions[c].strip() for c in CONDITIONS):
        raise ValueError("each condition needs a non-empty string")
    return {"version": value["version"], "conditions": conditions, "common": value["common"]}


def render_prompt(task: dict[str, Any], config: dict[str, Any], condition: str) -> str:
    if condition not in CONDITIONS:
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
        for condition in CONDITIONS:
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
    return {
        "schema_version": SCHEMA_VERSION,
        "config_version": config["version"],
        "seed": seed,
        "repetitions": repetitions,
        "task_count": len(tasks),
        "trial_count": len(trials),
        "tasks_sha256": file_sha256(tasks_path),
        "config_sha256": file_sha256(config_path),
        "rubric_sha256": file_sha256(rubric_path) if rubric_path else None,
        "trials": trials,
    }


def index_plan(plan: dict[str, Any]) -> dict[str, dict[str, Any]]:
    trials = plan.get("trials")
    if not isinstance(trials, list):
        raise ValueError("plan needs a trials list")
    indexed = {}
    for trial in trials:
        if not isinstance(trial, dict) or not isinstance(trial.get("trial_id"), str):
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
) -> pathlib.Path:
    trials = index_plan(plan)
    if trial_id not in trials:
        raise ValueError(f"trial is absent from plan: {trial_id}")
    trial = trials[trial_id]
    task = {"id": trial["task_id"], "domain": trial["domain"], "prompt": ""}
    # The plan's prompt digest binds the captured session to the rendered input.
    rendered_prompt_hash = trial.get("prompt_sha256")
    if not isinstance(rendered_prompt_hash, str):
        raise ValueError("trial has no prompt_sha256")
    try:
        parsed = json.loads(response_text)
        parse_error = None
    except json.JSONDecodeError as exc:
        parsed = None
        parse_error = str(exc)
    envelope = {
        "schema_version": SCHEMA_VERSION,
        "trial": trial,
        "plan": {
            "seed": plan.get("seed"),
            "config_version": plan.get("config_version"),
            "tasks_sha256": plan.get("tasks_sha256"),
            "config_sha256": plan.get("config_sha256"),
        },
        "input": {"prompt_sha256": rendered_prompt_hash},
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
    trial_id = record.get("trial", {}).get("trial_id")
    body = {key: value for key, value in record.items() if key != "integrity"}
    if record.get("integrity", {}).get("record_sha256") != sha256_text(canonical_json(body)):
        raise ValueError(f"record content digest mismatch: {trial_id}")
    expected = index_plan(plan).get(trial_id)
    if expected is None or record.get("trial") != expected:
        raise ValueError(f"record trial is not the frozen plan trial: {trial_id}")
    if record.get("input", {}).get("prompt_sha256") != expected.get("prompt_sha256"):
        raise ValueError(f"record prompt digest does not match the frozen plan: {trial_id}")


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


def score_records(records_dir: pathlib.Path, rubric_path: pathlib.Path, plan: dict[str, Any] | None = None) -> list[dict[str, Any]]:
    rubric = _load_rubric(rubric_path)
    if plan is not None:
        _check_rubric_binding(plan, rubric_path)
    result = []
    for path in sorted(records_dir.glob("*.json")):
        record = load_json(path)
        if plan is not None:
            _validate_record_against_plan(record, plan)
        result.append({"trial_id": record["trial"]["trial_id"], "score": score_response(record, rubric)})
    return result


def _ordered_record_paths(records_dir: pathlib.Path) -> list[pathlib.Path]:
    paths = list(records_dir.glob("*.json"))
    return sorted(paths, key=lambda path: sha256_text(canonical_json(load_json(path))))


def blind_review(records_dir: pathlib.Path, rubric_path: pathlib.Path | dict[str, Any], plan: dict[str, Any] | None = None) -> list[dict[str, Any]]:
    rubric = _load_rubric(rubric_path)
    if plan is not None and isinstance(rubric_path, pathlib.Path):
        _check_rubric_binding(plan, rubric_path)
    result = []
    for index, path in enumerate(_ordered_record_paths(records_dir), start=1):
        record = load_json(path)
        if plan is not None:
            _validate_record_against_plan(record, plan)
        task_id = record["trial"]["task_id"]
        spec = rubric.get("tasks", {}).get(task_id, {})
        response = record.get("response", {})
        result.append({
            "review_id": f"review-{index:04d}",
            "task_id": task_id,
            "domain": record["trial"].get("domain"),
            "response": response.get("parsed_json"),
            "raw_text": response.get("raw_text", ""),
            "parse_error": response.get("parse_error"),
            "criteria": spec.get("criteria", []),
        })
    return result


def unblind_review(records_dir: pathlib.Path) -> list[dict[str, Any]]:
    """Export the condition mapping only through an explicit opt-in command."""
    result = []
    for index, path in enumerate(_ordered_record_paths(records_dir), start=1):
        record = load_json(path)
        trial = record["trial"]
        result.append({
            "review_id": f"review-{index:04d}",
            "trial_id": trial["trial_id"],
            "task_id": trial["task_id"],
            "condition": trial["condition"],
            "repetition": trial.get("repetition"),
        })
    return result


def summarize(plan: dict[str, Any], records_dir: pathlib.Path, rubric_path: pathlib.Path | dict[str, Any] | None) -> dict[str, Any]:
    rubric = _load_rubric(rubric_path) if rubric_path else {"tasks": {}}
    if isinstance(rubric_path, pathlib.Path):
        _check_rubric_binding(plan, rubric_path)
    expected = {trial["trial_id"]: trial for trial in plan.get("trials", [])}
    rows = {path.stem: load_json(path) for path in records_dir.glob("*.json")}
    by_condition: dict[str, dict[str, Any]] = {c: {"planned": 0, "captured": 0, "missing": 0, "failures": 0, "parse_errors": 0, "exact_passes": 0, "scored": 0, "prompt_chars": 0, "input_tokens": 0, "output_tokens": 0, "reasoning_tokens": 0, "elapsed_seconds": 0.0, "unknown_resource_values": 0} for c in CONDITIONS}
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
            if isinstance(metadata.get(key), int) and not isinstance(metadata.get(key), bool):
                stats[key] += metadata[key]
            else:
                stats["unknown_resource_values"] += 1
        if isinstance(metadata.get("elapsed_seconds"), (int, float)) and not isinstance(metadata.get("elapsed_seconds"), bool):
            stats["elapsed_seconds"] += metadata["elapsed_seconds"]
        else:
            stats["unknown_resource_values"] += 1
        score = score_response(record, rubric)
        if score.get("exact_pass") is not None:
            stats["scored"] += 1
            stats["exact_passes"] += int(bool(score["exact_pass"]))
    # A session ID should identify one independent assistant session. Reuse is
    # reported so it cannot silently masquerade as independent replication.
    session_trials: dict[str, list[str]] = {}
    model_versions: set[tuple[str, str]] = set()
    for record in rows.values():
        metadata = record.get("metadata", {})
        session_id = metadata.get("session_id")
        if isinstance(session_id, str) and session_id and session_id != "unknown":
            session_trials.setdefault(session_id, []).append(record["trial"]["trial_id"])
        model_versions.add((str(metadata.get("model", "unknown")), str(metadata.get("model_version", "unknown"))))
    duplicates = {sid: tids for sid, tids in session_trials.items() if len(tids) > 1}

    pair_rows = []
    pair_counts = {"wins": 0, "ties": 0, "losses": 0, "missing": 0}
    by_key = {(trial.get("task_id"), trial.get("repetition"), trial.get("condition")): trial for trial in expected.values()}
    for task_id, repetition in sorted({(trial.get("task_id"), trial.get("repetition")) for trial in expected.values()}):
        b_trial = by_key.get((task_id, repetition, "B"))
        d_trial = by_key.get((task_id, repetition, "D"))
        if b_trial is None or d_trial is None:
            continue
        b_record = rows.get(b_trial["trial_id"])
        d_record = rows.get(d_trial["trial_id"])
        b_score = score_response(b_record, rubric).get("exact_pass") if b_record else None
        d_score = score_response(d_record, rubric).get("exact_pass") if d_record else None
        if not isinstance(b_score, bool) or not isinstance(d_score, bool):
            outcome = "missing"
            pair_counts["missing"] += 1
        elif d_score and not b_score:
            outcome = "win"
            pair_counts["wins"] += 1
        elif d_score == b_score:
            outcome = "tie"
            pair_counts["ties"] += 1
        else:
            outcome = "loss"
            pair_counts["losses"] += 1
        pair_rows.append({"task_id": task_id, "repetition": repetition, "outcome": outcome})
    return {
        "schema_version": SCHEMA_VERSION,
        "planned_trials": len(expected),
        "conditions": by_condition,
        "metadata_checks": {
            "duplicate_session_ids": duplicates,
            "mixed_model_metadata": len(model_versions) > 1,
            "model_versions": [{"model": model, "model_version": version} for model, version in sorted(model_versions)],
        },
        "paired_comparison": {"D_vs_B": pair_counts | {"pairs": pair_rows}},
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
    p.add_argument("--condition", choices=CONDITIONS, required=True)
    p.add_argument("--plan", type=pathlib.Path, help="frozen plan used to verify task/config digests")
    p.add_argument("--output", type=pathlib.Path)
    p = sub.add_parser("capture", help="capture one manually obtained response")
    p.add_argument("--plan", type=pathlib.Path, required=True)
    p.add_argument("--trial-id", required=True)
    p.add_argument("--response-file", type=pathlib.Path, required=True)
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
            capture_record(plan, args.trial_id, config, response_text, metadata, args.output_dir)
        elif args.command == "score":
            plan = load_json(args.plan)
            write_json_once(args.output, {"schema_version": SCHEMA_VERSION, "records": score_records(args.records_dir, args.rubric, plan)})
        elif args.command == "blind-review":
            plan = load_json(args.plan)
            write_json_once(args.output, {"schema_version": SCHEMA_VERSION, "reviews": blind_review(args.records_dir, args.rubric, plan)})
        elif args.command == "unblind":
            write_json_once(args.output, {"schema_version": SCHEMA_VERSION, "mapping": unblind_review(args.records_dir)})
        elif args.command == "summarize":
            plan = load_json(args.plan)
            write_json_once(args.output, summarize(plan, args.records_dir, args.rubric))
        return 0
    except (OSError, ValueError, FileExistsError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
