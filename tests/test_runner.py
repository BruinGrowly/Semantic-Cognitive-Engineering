import json
import pathlib
import sys
import tempfile
import unittest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))

from experiments.runner.runner import (
    blind_review,
    capture_record,
    check_render_binding,
    make_plan,
    render_prompt,
    score_response,
    summarize,
)


class RunnerTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = pathlib.Path(self.tmp.name)
        self.tasks_path = self.root / "tasks.json"
        self.config_path = self.root / "config.json"
        self.tasks_path.write_text(json.dumps({"tasks": [{"id": "t1", "domain": "logic", "prompt": "Compute 2+2."}, {"id": "t2", "domain": "transfer", "prompt": "Name the pattern."}]}), encoding="utf-8")
        self.config_path.write_text(json.dumps({"version": "v1", "common": "Common", "conditions": {c: c for c in "ABCD"}}), encoding="utf-8")

    def tearDown(self):
        self.tmp.cleanup()

    def test_plan_has_4_conditions_twice_and_is_reproducible(self):
        first = make_plan(self.tasks_path, self.config_path, 9)
        second = make_plan(self.tasks_path, self.config_path, 9)
        self.assertEqual(first, second)
        self.assertEqual(first["trial_count"], 16)
        self.assertEqual({t["condition"] for t in first["trials"]}, set("ABCD"))
        self.assertEqual(len({t["trial_id"] for t in first["trials"]}), 16)

    def test_render_binds_condition_and_task(self):
        config = json.loads(self.config_path.read_text())
        prompt = render_prompt({"id": "x", "domain": "logic", "prompt": "Question"}, config, "C")
        self.assertIn("Working instructions", prompt)
        self.assertNotIn("Condition C", prompt)
        self.assertNotIn("Task (logic)", prompt)
        self.assertIn("Question", prompt)
        self.assertIn("answer", prompt)

    def test_capture_score_blind_and_summary(self):
        plan = make_plan(self.tasks_path, self.config_path, 1)
        trial = plan["trials"][0]
        record_dir = self.root / "raw"
        record = capture_record(plan, trial["trial_id"], {}, '{"answer":{"value":4},"explanation":"arithmetic"}', {"model": "offline", "input_tokens": 4, "output_tokens": 3}, record_dir)
        self.assertTrue(record.exists())
        rubric = {"tasks": {"t1": {"expected": {"value": 4}, "criteria": ["shows result"]}}}
        scored = score_response(json.loads(record.read_text()), rubric)
        self.assertTrue(scored["exact_pass"])
        reviews = blind_review(record_dir, rubric)
        self.assertNotIn("condition", reviews[0])
        summary = summarize(plan, record_dir, None)
        self.assertEqual(summary["planned_trials"], 16)
        self.assertEqual(sum(x["captured"] for x in summary["conditions"].values()), 1)

    def test_exact_json_types_and_contract_are_verified(self):
        plan = make_plan(self.tasks_path, self.config_path, 1)
        trial = plan["trials"][0]
        record = {
            "trial": {"task_id": trial["task_id"]},
            "response": {"parsed_json": {"answer": {"value": 1}, "explanation": "x"}, "parse_error": None},
            "metadata": {},
        }
        rubric = {"tasks": {trial["task_id"]: {"expected": {"value": True}, "criteria": []}}}
        self.assertFalse(score_response(record, rubric)["exact_pass"])
        record["response"]["parsed_json"] = {"answer": {"value": True}, "explanation": "x", "extra": 1}
        self.assertFalse(score_response(record, rubric)["exact_pass"])
        record["response"]["parsed_json"] = {"answer": {"value": True}, "explanation": "x"}
        record["metadata"]["failure"] = "operator failure"
        self.assertFalse(score_response(record, rubric)["exact_pass"])

    def test_plan_rubric_and_render_binding(self):
        rubric_path = self.root / "rubric.json"
        rubric_path.write_text(json.dumps({"tasks": {}}), encoding="utf-8")
        plan = make_plan(self.tasks_path, self.config_path, 1, rubric_path=rubric_path)
        self.assertEqual(plan["rubric_sha256"], __import__("hashlib").sha256(rubric_path.read_bytes()).hexdigest())
        task = {"id": "t1", "domain": "logic", "prompt": "Compute 2+2."}
        check_render_binding(plan, self.tasks_path, self.config_path, task, "A")


if __name__ == "__main__":
    unittest.main()
