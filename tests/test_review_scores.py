import json
import pathlib
import sys
import tempfile
import unittest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))

from experiments.runner.review_scores import aggregate, adjudicate, import_scores, make_packet
from experiments.runner.runner import assignment_commitment, canonical_json, sha256_text


class ReviewScoreTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = pathlib.Path(self.tmp.name)
        self.plan_path = self.root / "plan.json"
        plan_body = {"schema_version": "sce-runner-v0.2", "trials": [
            {"trial_id": "t1__A__r1", "task_id": "t1", "condition": "A", "repetition": 1},
            {"trial_id": "t2__B__r1", "task_id": "t2", "condition": "B", "repetition": 1},
        ]}
        plan_body["plan_sha256"] = sha256_text(canonical_json({key: value for key, value in plan_body.items()}))
        self.plan_path.write_text(json.dumps(plan_body), encoding="utf-8")
        self.blind = self.root / "blind.json"
        blind_body = {"schema_version": "sce-runner-v0.2", "plan_sha256": plan_body["plan_sha256"], "reviews": [
            {"review_id": "review-0001", "task_id": "t1", "domain": "logic", "response": {"answer": {"x": 1}}, "raw_text": "{}", "parse_error": None, "criteria": ["answer is correct", "explanation checks scope"], "assignment_commitment": assignment_commitment(plan_body["trials"][0], "a" * 64)},
            {"review_id": "review-0002", "task_id": "t2", "domain": "transfer", "response": {"answer": {"x": 2}}, "raw_text": "{}", "parse_error": None, "criteria": ["answer is correct"], "assignment_commitment": assignment_commitment(plan_body["trials"][1], "b" * 64)},
        ]}
        blind_body["snapshot_sha256"] = sha256_text(canonical_json(blind_body["reviews"]))
        self.blind.write_text(json.dumps(blind_body), encoding="utf-8")
        self.packet_path = self.root / "packet.json"
        self.packet = make_packet(self.blind, self.plan_path)
        self.packet_path.write_text(json.dumps(self.packet), encoding="utf-8")

    def tearDown(self):
        self.tmp.cleanup()

    def _scores(self, reviewer_id, values, name):
        source = self.root / f"{name}-input.json"
        source.write_text(json.dumps({"packet_digest": self.packet["packet_digest"], "ballot_id": f"ballot-{name}", "reviewer_id": reviewer_id, "scores": [
            {"review_id": "review-0001", "criterion_votes": {"c001": values[0], "c002": values[1]}},
            {"review_id": "review-0002", "criterion_votes": {"c001": values[2]}},
        ]}), encoding="utf-8")
        output = self.root / f"{name}.json"
        import_scores(self.packet_path, source, output)
        return output

    def test_packet_import_adjudicate_and_aggregate(self):
        first = self._scores("reviewer-01", (True, False, True), "one")
        second = self._scores("reviewer-02", (True, True, False), "two")
        decision_input = self.root / "decisions.json"
        artifacts = [{"filename": path.name, "sha256": __import__("hashlib").sha256(path.read_bytes()).hexdigest()} for path in [first, second]]
        decision_input.write_text(json.dumps({"packet_digest": self.packet["packet_digest"], "score_artifacts": artifacts, "adjudicator_id": "adjudicator-01", "decisions": [
            {"review_id": "review-0001", "criterion_decisions": {"c002": {"verdict": True, "rationale": "The scope is stated."}}}
        ]}), encoding="utf-8")
        adjudication_path = self.root / "adjudication.json"
        adjudicate(self.packet_path, [first, second], decision_input, adjudication_path)
        mapping = self.root / "mapping.json"
        mapping_rows = [
            {"review_id": "review-0001", "trial_id": "t1__A__r1", "task_id": "t1", "condition": "A", "repetition": 1, "source_record_sha256": "a" * 64},
            {"review_id": "review-0002", "trial_id": "t2__B__r1", "task_id": "t2", "condition": "B", "repetition": 1, "source_record_sha256": "b" * 64},
        ]
        mapping.write_text(json.dumps({"plan_sha256": self.packet["plan_sha256"], "snapshot_sha256": sha256_text(canonical_json(mapping_rows)), "mapping": mapping_rows}), encoding="utf-8")
        aggregate_path = self.root / "aggregate.json"
        aggregate(self.packet_path, [first, second], mapping, adjudication_path, aggregate_path)
        report = json.loads(aggregate_path.read_text())
        self.assertEqual(report["planned_reviews"], 2)
        self.assertEqual(report["mapped_reviews"], 2)
        self.assertEqual(report["disagreement_criterion_count"], 2)
        self.assertEqual(report["incomplete_review_count"], 1)
        self.assertEqual(report["conditions"]["A"]["adjudicated_pass"], 1)
        self.assertEqual(report["conditions"]["B"]["adjudicated_unknown"], 1)
        mapping_rows[0]["condition"] = "C"
        mapping.write_text(json.dumps({"plan_sha256": self.packet["plan_sha256"], "snapshot_sha256": sha256_text(canonical_json(mapping_rows)), "mapping": mapping_rows}), encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "does not open"):
            aggregate(self.packet_path, [first, second], mapping, adjudication_path, self.root / "altered.json")

    def test_rejects_duplicate_and_mismatched_review_inputs(self):
        bad = self.root / "bad.json"
        bad.write_text(json.dumps({"packet_digest": self.packet["packet_digest"], "ballot_id": "bad-ballot", "reviewer_id": "reviewer-01", "scores": [
            {"review_id": "review-0001", "criterion_votes": {"c001": True, "c002": True}},
            {"review_id": "review-0001", "criterion_votes": {"c001": True, "c002": True}},
        ]}), encoding="utf-8")
        with self.assertRaises(ValueError):
            import_scores(self.packet_path, bad, self.root / "bad-output.json")
        changed = json.loads(self.packet_path.read_text())
        changed["packet_digest"] = "0" * 64
        changed_path = self.root / "changed-packet.json"
        changed_path.write_text(json.dumps(changed), encoding="utf-8")
        with self.assertRaises(ValueError):
            import_scores(changed_path, bad, self.root / "changed-output.json")

    def test_requires_explicit_packet_and_score_bindings(self):
        missing_digest = self.root / "missing-digest.json"
        missing_digest.write_text(json.dumps({"ballot_id": "b", "reviewer_id": "reviewer-01", "scores": []}), encoding="utf-8")
        with self.assertRaises(ValueError):
            import_scores(self.packet_path, missing_digest, self.root / "missing-digest-output.json")

        first = self._scores("reviewer-01", (True, True, True), "bound-one")
        second = self._scores("reviewer-02", (True, True, True), "bound-two")
        bad_decisions = self.root / "bad-decisions.json"
        bad_decisions.write_text(json.dumps({
            "packet_digest": self.packet["packet_digest"],
            "score_artifacts": [{"filename": first.name, "sha256": "0" * 64}],
            "adjudicator_id": "adjudicator-01",
            "decisions": [],
        }), encoding="utf-8")
        with self.assertRaises(ValueError):
            adjudicate(self.packet_path, [first, second], bad_decisions, self.root / "bad-adjudication.json")

    def test_single_reviewer_has_unknown_consensus(self):
        first = self._scores("reviewer-01", (True, True, True), "single")
        mapping_rows = [
            {"review_id": "review-0001", "trial_id": "t1__A__r1", "task_id": "t1", "condition": "A", "repetition": 1, "source_record_sha256": "a" * 64},
            {"review_id": "review-0002", "trial_id": "t2__B__r1", "task_id": "t2", "condition": "B", "repetition": 1, "source_record_sha256": "b" * 64},
        ]
        mapping = self.root / "single-mapping.json"
        mapping.write_text(json.dumps({"plan_sha256": self.packet["plan_sha256"], "snapshot_sha256": sha256_text(canonical_json(mapping_rows)), "mapping": mapping_rows}), encoding="utf-8")
        output = self.root / "single-aggregate.json"
        aggregate(self.packet_path, [first], mapping, None, output)
        report = json.loads(output.read_text())
        self.assertTrue(all(row["criterion_status"]["c001"]["consensus"] is None for row in report["reviews"]))
        self.assertEqual(report["conditions"]["A"]["adjudicated_unknown"], 1)


if __name__ == "__main__":
    unittest.main()
