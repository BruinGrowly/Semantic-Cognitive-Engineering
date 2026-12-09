"""Auditable import, adjudication, and aggregation for blinded rubric reviews.

This module handles reviewer annotations after the existing runner has created a
condition-blinded review packet. It has no model or network dependency. Every
artifact is write-once and binds to the packet snapshot and its response
snapshots.
"""

from __future__ import annotations

import argparse
import datetime as _dt
import hashlib
import json
import pathlib
import sys
from collections import defaultdict
from typing import Any, Iterable

from .runner import assignment_commitment, canonical_json, load_json, sha256_text, write_json_once


SCHEMA_VERSION = "sce-review-v0.1"


def _utc_now() -> str:
    return _dt.datetime.now(_dt.timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")


def _require_object(value: Any, label: str) -> dict[str, Any]:
    if not isinstance(value, dict):
        raise ValueError(f"{label} must be an object")
    return value


def _nonempty(value: Any, label: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"{label} must be a non-empty string")
    return value


def _bool(value: Any, label: str) -> bool:
    if type(value) is not bool:
        raise ValueError(f"{label} must be a JSON boolean")
    return value


def _plan_sha256(plan_path: pathlib.Path) -> str:
    plan = _require_object(load_json(plan_path), "runner plan")
    declared = _nonempty(plan.get("plan_sha256"), "runner plan_sha256")
    body = {key: value for key, value in plan.items() if key != "plan_sha256"}
    if declared != sha256_text(canonical_json(body)):
        raise ValueError("runner plan self-digest is invalid")
    trials = plan.get("trials")
    if not isinstance(trials, list) or not trials:
        raise ValueError("runner plan must contain trials")
    trial_ids = [trial.get("trial_id") for trial in trials if isinstance(trial, dict)]
    if len(trial_ids) != len(set(trial_ids)) or any(not isinstance(item, str) for item in trial_ids):
        raise ValueError("runner plan contains duplicate or malformed trial IDs")
    return declared


def _snapshot_sha256(blind: dict[str, Any]) -> str:
    reviews = blind.get("reviews")
    if not isinstance(reviews, list):
        raise ValueError("blind review export reviews must be a list")
    return sha256_text(canonical_json(reviews))


def _packet_content(blind: dict[str, Any], plan_sha256: str) -> dict[str, Any]:
    if blind.get("plan_sha256") != plan_sha256:
        raise ValueError("blind review does not bind to the authenticated runner plan")
    reviews = blind.get("reviews")
    if not isinstance(reviews, list) or not reviews:
        raise ValueError("blind review export must contain a non-empty reviews list")
    seen: set[str] = set()
    packet_reviews = []
    for review in reviews:
        review = _require_object(review, "review")
        review_id = _nonempty(review.get("review_id"), "review_id")
        if review_id in seen:
            raise ValueError(f"duplicate review id: {review_id}")
        seen.add(review_id)
        criteria = review.get("criteria")
        if not isinstance(criteria, list) or any(not isinstance(item, str) or not item.strip() for item in criteria):
            raise ValueError(f"review {review_id} needs non-empty string criteria")
        commitment = _nonempty(review.get("assignment_commitment"), f"assignment_commitment for {review_id}")
        criteria_ids = [f"c{index:03d}" for index in range(1, len(criteria) + 1)]
        snapshot = {
            "review_id": review_id,
            "task_id": review.get("task_id"),
            "domain": review.get("domain"),
            "response": review.get("response"),
            "raw_text": review.get("raw_text", ""),
            "parse_error": review.get("parse_error"),
            "criteria": criteria,
            "criteria_ids": criteria_ids,
            "assignment_commitment": commitment,
        }
        snapshot["response_snapshot_sha256"] = sha256_text(canonical_json(snapshot))
        packet_reviews.append(snapshot)
    return {"schema_version": SCHEMA_VERSION, "plan_sha256": plan_sha256, "snapshot_sha256": _snapshot_sha256(blind), "reviews": packet_reviews}


def make_packet(blind_path: pathlib.Path, plan_path: pathlib.Path) -> dict[str, Any]:
    blind = load_json(blind_path)
    plan_sha256 = _plan_sha256(plan_path)
    declared_snapshot = blind.get("snapshot_sha256")
    if declared_snapshot != _snapshot_sha256(blind):
        raise ValueError("blind review snapshot digest does not match export")
    content = _packet_content(blind, plan_sha256)
    return {
        "schema_version": SCHEMA_VERSION,
        "packet_digest": sha256_text(canonical_json(content)),
        "plan_sha256": plan_sha256,
        "created_utc": _utc_now(),
        "source_blind_export_sha256": hashlib.sha256(blind_path.read_bytes()).hexdigest(),
        "source_plan_sha256": plan_sha256,
        "packet": content,
    }


def _load_packet(path: pathlib.Path) -> dict[str, Any]:
    packet = _require_object(load_json(path), "packet")
    if packet.get("schema_version") != SCHEMA_VERSION:
        raise ValueError("unsupported review packet schema")
    content = _require_object(packet.get("packet"), "packet content")
    digest = packet.get("packet_digest")
    if digest != sha256_text(canonical_json(content)):
        raise ValueError("review packet digest does not match packet content")
    if packet.get("plan_sha256") != content.get("plan_sha256") or packet.get("source_plan_sha256") != content.get("plan_sha256"):
        raise ValueError("review packet plan binding is invalid")
    return packet


def _packet_index(packet: dict[str, Any]) -> dict[str, dict[str, Any]]:
    reviews = packet["packet"].get("reviews")
    if not isinstance(reviews, list):
        raise ValueError("packet reviews must be a list")
    result: dict[str, dict[str, Any]] = {}
    for review in reviews:
        review_id = _nonempty(review.get("review_id"), "packet review_id")
        if review_id in result:
            raise ValueError(f"duplicate packet review id: {review_id}")
        expected_snapshot = review.get("response_snapshot_sha256")
        copy = dict(review)
        copy.pop("response_snapshot_sha256", None)
        if expected_snapshot != sha256_text(canonical_json(copy)):
            raise ValueError(f"response snapshot digest mismatch: {review_id}")
        result[review_id] = review
    return result


def _score_payload(packet: dict[str, Any], reviewer_id: str, scores: Any) -> dict[str, Any]:
    reviewer_id = _nonempty(reviewer_id, "reviewer_id")
    if not isinstance(scores, list):
        raise ValueError("scores must be a list")
    expected = _packet_index(packet)
    seen: set[str] = set()
    normalized = []
    for row in scores:
        row = _require_object(row, "score row")
        review_id = _nonempty(row.get("review_id"), "score review_id")
        if review_id in seen:
            raise ValueError(f"duplicate score row: {review_id}")
        if review_id not in expected:
            raise ValueError(f"score references an unexpected review: {review_id}")
        seen.add(review_id)
        votes = _require_object(row.get("criterion_votes"), f"criterion_votes for {review_id}")
        criterion_ids = expected[review_id]["criteria_ids"]
        if set(votes) != set(criterion_ids):
            raise ValueError(f"criterion votes do not match packet for {review_id}")
        normalized.append({"review_id": review_id, "criterion_votes": {key: _bool(votes[key], f"{review_id}.{key}") for key in criterion_ids}})
    missing = set(expected) - seen
    if missing:
        raise ValueError(f"scores are incomplete, missing: {sorted(missing)}")
    return {"schema_version": SCHEMA_VERSION, "packet_digest": packet["packet_digest"], "reviewer_id": reviewer_id, "scores": normalized}


def import_scores(packet_path: pathlib.Path, input_path: pathlib.Path, output_path: pathlib.Path) -> None:
    packet = _load_packet(packet_path)
    submitted = _require_object(load_json(input_path), "review score input")
    if submitted.get("packet_digest") != packet["packet_digest"]:
        raise ValueError("review ballot packet_digest is missing or incorrect")
    ballot_id = _nonempty(submitted.get("ballot_id"), "ballot_id")
    payload = _score_payload(packet, submitted.get("reviewer_id"), submitted.get("scores"))
    payload["ballot_id"] = ballot_id
    payload["source_input_sha256"] = hashlib.sha256(input_path.read_bytes()).hexdigest()
    payload["imported_utc"] = _utc_now()
    write_json_once(output_path, payload)


def _load_score(path: pathlib.Path, packet: dict[str, Any]) -> dict[str, Any]:
    score = _require_object(load_json(path), "review score")
    if score.get("schema_version") != SCHEMA_VERSION or score.get("packet_digest") != packet["packet_digest"]:
        raise ValueError(f"score packet binding mismatch: {path}")
    _nonempty(score.get("ballot_id"), "ballot_id")
    if not score.get("source_input_sha256"):
        raise ValueError(f"score ballot provenance is missing: {path}")
    return score


def _reviewer_rows(paths: list[pathlib.Path], packet: dict[str, Any]) -> list[dict[str, Any]]:
    if not paths:
        raise ValueError("at least one reviewer score file is required")
    rows = []
    reviewer_ids: set[str] = set()
    for path in paths:
        score = _load_score(path, packet)
        reviewer_id = _nonempty(score.get("reviewer_id"), "reviewer_id")
        if reviewer_id in reviewer_ids:
            raise ValueError(f"duplicate reviewer id: {reviewer_id}")
        reviewer_ids.add(reviewer_id)
        normalized = _score_payload(packet, reviewer_id, score.get("scores"))
        rows.append(normalized)
    return rows


def adjudicate(packet_path: pathlib.Path, score_paths: list[pathlib.Path], decision_path: pathlib.Path, output_path: pathlib.Path) -> None:
    packet = _load_packet(packet_path)
    reviewers = _reviewer_rows(score_paths, packet)
    submitted = _require_object(load_json(decision_path), "adjudication input")
    if submitted.get("packet_digest") != packet["packet_digest"]:
        raise ValueError("adjudication packet_digest is missing or incorrect")
    expected_artifacts = sorted({path.name: hashlib.sha256(path.read_bytes()).hexdigest() for path in score_paths}.items())
    submitted_artifacts = submitted.get("score_artifacts")
    if not isinstance(submitted_artifacts, list) or sorted((row.get("filename"), row.get("sha256")) for row in submitted_artifacts if isinstance(row, dict)) != expected_artifacts:
        raise ValueError("adjudication score_artifacts do not match imported score files")
    adjudicator_id = _nonempty(submitted.get("adjudicator_id"), "adjudicator_id")
    if adjudicator_id in {row["reviewer_id"] for row in reviewers}:
        raise ValueError("adjudicator must be independent of the reviewers")
    decisions = submitted.get("decisions")
    if not isinstance(decisions, list):
        raise ValueError("decisions must be a list")
    expected = _packet_index(packet)
    seen: set[str] = set()
    normalized = []
    for row in decisions:
        row = _require_object(row, "adjudication row")
        review_id = _nonempty(row.get("review_id"), "adjudication review_id")
        if review_id in seen or review_id not in expected:
            raise ValueError(f"duplicate or unexpected adjudication review: {review_id}")
        seen.add(review_id)
        verdicts = _require_object(row.get("criterion_decisions"), f"criterion_decisions for {review_id}")
        expected_ids = expected[review_id]["criteria_ids"]
        if not set(verdicts).issubset(expected_ids):
            raise ValueError(f"unexpected criterion decision for {review_id}")
        out = {}
        for criterion_id, decision in verdicts.items():
            decision = _require_object(decision, f"decision {review_id}.{criterion_id}")
            out[criterion_id] = {"verdict": _bool(decision.get("verdict"), f"{review_id}.{criterion_id}.verdict"), "rationale": _nonempty(decision.get("rationale"), f"{review_id}.{criterion_id}.rationale")}
        normalized.append({"review_id": review_id, "criterion_decisions": out})
    payload = {"schema_version": SCHEMA_VERSION, "packet_digest": packet["packet_digest"], "score_artifacts": [{"filename": name, "sha256": digest} for name, digest in expected_artifacts], "adjudicator_id": adjudicator_id, "decisions": normalized, "source_input_sha256": hashlib.sha256(decision_path.read_bytes()).hexdigest(), "adjudicated_utc": _utc_now()}
    write_json_once(output_path, payload)


def _decision_index(adjudication_path: pathlib.Path, packet: dict[str, Any], score_paths: list[pathlib.Path]) -> tuple[str, dict[str, dict[str, Any]]]:
    value = _require_object(load_json(adjudication_path), "adjudication")
    if value.get("schema_version") != SCHEMA_VERSION or value.get("packet_digest") != packet["packet_digest"]:
        raise ValueError("adjudication packet binding mismatch")
    expected_artifacts = sorted({path.name: hashlib.sha256(path.read_bytes()).hexdigest() for path in score_paths}.items())
    actual_artifacts = value.get("score_artifacts")
    if not isinstance(actual_artifacts, list) or sorted((row.get("filename"), row.get("sha256")) for row in actual_artifacts if isinstance(row, dict)) != expected_artifacts:
        raise ValueError("adjudication score artifacts do not match current score files")
    decisions: dict[str, dict[str, Any]] = {}
    for row in value.get("decisions", []):
        review_id = _nonempty(row.get("review_id"), "adjudication review_id")
        if review_id in decisions:
            raise ValueError(f"duplicate adjudication row: {review_id}")
        decisions[review_id] = row.get("criterion_decisions", {})
    return _nonempty(value.get("adjudicator_id"), "adjudicator_id"), decisions


def aggregate(packet_path: pathlib.Path, score_paths: list[pathlib.Path], mapping_path: pathlib.Path, adjudication_path: pathlib.Path | None, output_path: pathlib.Path) -> None:
    packet = _load_packet(packet_path)
    reviewers = _reviewer_rows(score_paths, packet)
    expected = _packet_index(packet)
    mapping_value = _require_object(load_json(mapping_path), "unblind mapping")
    if mapping_value.get("plan_sha256") != packet.get("plan_sha256"):
        raise ValueError("unblind mapping plan binding mismatch")
    mapping = mapping_value.get("mapping")
    if not isinstance(mapping, list):
        raise ValueError("unblind mapping must contain a mapping list")
    mapping_snapshot = sha256_text(canonical_json(mapping))
    if mapping_value.get("snapshot_sha256") != mapping_snapshot:
        raise ValueError("unblind mapping snapshot digest does not match mapping")
    mapping_by_review: dict[str, dict[str, Any]] = {}
    trial_ids: set[str] = set()
    for row in mapping:
        row = _require_object(row, "mapping row")
        review_id = _nonempty(row.get("review_id"), "mapping review_id")
        trial_id = _nonempty(row.get("trial_id"), "mapping trial_id")
        if review_id in mapping_by_review or trial_id in trial_ids:
            raise ValueError("unblind mapping is not one-to-one")
        if review_id not in expected:
            raise ValueError(f"mapping references unexpected review: {review_id}")
        if row.get("task_id") != expected[review_id].get("task_id"):
            raise ValueError(f"mapping task does not match packet review: {review_id}")
        _nonempty(row.get("condition"), "mapping condition")
        if type(row.get("repetition")) is not int:
            raise ValueError(f"mapping repetition is not an integer: {review_id}")
        record_digest = _nonempty(row.get("source_record_sha256"), "mapping source record digest")
        if assignment_commitment(row, record_digest) != expected[review_id]["assignment_commitment"]:
            raise ValueError(f"mapping assignment does not open the packet commitment: {review_id}")
        mapping_by_review[review_id] = row
        trial_ids.add(trial_id)
    if set(mapping_by_review) != set(expected):
        raise ValueError("unblind mapping does not cover packet exactly")
    adjudicator_id = None
    decisions: dict[str, dict[str, Any]] = {}
    if adjudication_path is not None:
        adjudicator_id, decisions = _decision_index(adjudication_path, packet, score_paths)
        if adjudicator_id in {row["reviewer_id"] for row in reviewers}:
            raise ValueError("adjudicator must be independent")
    rows_by_reviewer = {row["reviewer_id"]: row for row in reviewers}
    review_ids = set(expected)
    per_review = []
    disagreement = 0
    incomplete = 0
    criterion_votes = defaultdict(list)
    for review_id in sorted(review_ids):
        criterion_ids = expected[review_id]["criteria_ids"]
        votes = [next(row for row in reviewer["scores"] if row["review_id"] == review_id)["criterion_votes"] for reviewer in reviewers]
        criterion_status = {}
        for criterion_id in criterion_ids:
            values = [vote[criterion_id] for vote in votes]
            if len(set(values)) > 1:
                disagreement += 1
            criterion_status[criterion_id] = {"reviewer_votes": values, "consensus": values[0] if len(values) >= 2 and len(set(values)) == 1 else None, "consensus_status": "agreed" if len(values) >= 2 and len(set(values)) == 1 else "unknown"}
            trial = mapping_by_review[review_id]
            criterion_votes[(trial["condition"], trial["task_id"], criterion_id)].extend(values)
        decision = decisions.get(review_id, {})
        final_values = {}
        for criterion_id in criterion_ids:
            consensus = criterion_status[criterion_id]["consensus"]
            adjudicated = decision.get(criterion_id, {}).get("verdict")
            if consensus is not None and adjudicated is not None and consensus != adjudicated:
                raise ValueError(f"adjudication conflicts with consensus: {review_id}.{criterion_id}")
            final_values[criterion_id] = consensus if consensus is not None else adjudicated
        if any(value is None for value in final_values.values()):
            incomplete += 1
            final = None
        else:
            final = all(final_values.values())
        per_review.append({"review_id": review_id, "trial_id": mapping_by_review[review_id]["trial_id"], "task_id": mapping_by_review[review_id].get("task_id"), "condition": mapping_by_review[review_id].get("condition"), "repetition": mapping_by_review[review_id].get("repetition"), "criterion_status": criterion_status, "adjudicated_criterion_verdicts": final_values, "review_verdict": final})
    conditions = sorted({row["condition"] for row in mapping_by_review.values()})
    by_condition = {}
    for condition in conditions:
        subset = [row for row in per_review if row["condition"] == condition]
        verdicts = [row["review_verdict"] for row in subset]
        by_condition[condition] = {
            "mapped": len(subset),
            "adjudicated_pass": sum(value is True for value in verdicts),
            "adjudicated_fail": sum(value is False for value in verdicts),
            "adjudicated_unknown": sum(value is None for value in verdicts),
            "criterion_votes": [
                {"task_id": task, "criterion_id": criterion, "true": values.count(True), "false": values.count(False)}
                for (mapped_condition, task, criterion), values in sorted(criterion_votes.items())
                if mapped_condition == condition
            ],
        }
    report = {"schema_version": SCHEMA_VERSION, "packet_digest": packet["packet_digest"], "plan_sha256": packet["plan_sha256"], "packet_snapshot_sha256": packet["packet"]["snapshot_sha256"], "mapping_sha256": hashlib.sha256(mapping_path.read_bytes()).hexdigest(), "mapping_snapshot_sha256": mapping_snapshot, "adjudicator_id": adjudicator_id, "reviewer_ids": sorted(rows_by_reviewer), "planned_reviews": len(expected), "mapped_reviews": len(mapping_by_review), "disagreement_criterion_count": disagreement, "incomplete_review_count": incomplete, "conditions": by_condition, "reviews": per_review, "generated_utc": _utc_now()}
    write_json_once(output_path, report)


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Import and aggregate auditable blinded rubric scores")
    sub = parser.add_subparsers(dest="command", required=True)
    packet = sub.add_parser("packet")
    packet.add_argument("--blind", type=pathlib.Path, required=True)
    packet.add_argument("--plan", type=pathlib.Path, required=True)
    packet.add_argument("--output", type=pathlib.Path, required=True)
    score = sub.add_parser("import")
    score.add_argument("--packet", type=pathlib.Path, required=True)
    score.add_argument("--input", type=pathlib.Path, required=True)
    score.add_argument("--output", type=pathlib.Path, required=True)
    adjudicate_cmd = sub.add_parser("adjudicate")
    adjudicate_cmd.add_argument("--packet", type=pathlib.Path, required=True)
    adjudicate_cmd.add_argument("--scores", type=pathlib.Path, nargs="+", required=True)
    adjudicate_cmd.add_argument("--input", type=pathlib.Path, required=True)
    adjudicate_cmd.add_argument("--output", type=pathlib.Path, required=True)
    aggregate_cmd = sub.add_parser("aggregate")
    aggregate_cmd.add_argument("--packet", type=pathlib.Path, required=True)
    aggregate_cmd.add_argument("--scores", type=pathlib.Path, nargs="+", required=True)
    aggregate_cmd.add_argument("--mapping", type=pathlib.Path, required=True)
    aggregate_cmd.add_argument("--adjudication", type=pathlib.Path)
    aggregate_cmd.add_argument("--output", type=pathlib.Path, required=True)
    return parser


def main(argv: Iterable[str] | None = None) -> int:
    args = _parser().parse_args(list(argv) if argv is not None else None)
    try:
        if args.command == "packet":
            write_json_once(args.output, make_packet(args.blind, args.plan))
        elif args.command == "import":
            import_scores(args.packet, args.input, args.output)
        elif args.command == "adjudicate":
            adjudicate(args.packet, args.scores, args.input, args.output)
        else:
            aggregate(args.packet, args.scores, args.mapping, args.adjudication, args.output)
        return 0
    except (OSError, ValueError, FileExistsError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
