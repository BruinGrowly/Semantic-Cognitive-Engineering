import json
from pathlib import Path
import unittest

from cognition.build_composition import build, VARIANTS
from cognition.render_activation import render
from experiments.token_audit import audit


ROOT = Path(__file__).resolve().parents[1]


class CompositionTests(unittest.TestCase):
    def setUp(self):
        self.spec = json.loads((ROOT / "cognition/sce-demonstrator-v0.1.json").read_text(encoding="utf-8"))
        configs = ROOT / "experiments/configurations"
        self.control = (configs / "composition-control.md").read_text(encoding="utf-8")
        self.pilot = json.loads((configs / "pilot-v0.1.json").read_text(encoding="utf-8"))
        self.config = json.loads((configs / "composition-v0.2-proposed.json").read_text(encoding="utf-8"))

    def test_checked_in_conditions_match_renderer_and_original(self):
        self.assertEqual(build(self.spec, self.control, self.pilot["common"]), self.config)
        baseline = (ROOT / "cognition/activation.md").read_text(encoding="utf-8")
        routed = (ROOT / "cognition/activation-with-routing.md").read_text(encoding="utf-8")
        self.assertEqual(baseline, render(self.spec))
        self.assertEqual(baseline, self.pilot["conditions"]["D"])
        self.assertEqual(baseline, self.config["conditions"]["O"])
        self.assertEqual(routed, self.config["conditions"]["R"])
        self.assertEqual(len(self.spec["operations"]), 6)
        self.assertEqual(len(self.spec["routing"]), 9)
        self.assertEqual(len({(edge["from"], edge["to"]) for edge in self.spec["routing"]}), 9)

    def test_ablations_remove_only_declared_transition_statements(self):
        arms = self.config["conditions"]
        for condition, hidden in VARIANTS.items():
            actual = arms["R"]
            for edge in self.spec["routing"]:
                source, target = (edge["from"], edge["to"])
                if (source, target) in hidden:
                    when = edge["when"]
                    actual = actual.replace(
                        f"- Move from **{source}** to **{target}** when {when}.",
                        f"- Pause to review the current decision and any outstanding evidence when {when}.",
                    )
            self.assertEqual(actual, arms[condition])

    def test_audit_reports_mismatch_and_binds_rendered_prompts(self):
        task = {"id": "fixture", "domain": "fixture", "prompt": "Illustrative text."}
        same = audit([task], self.config, lambda _: 500, 0)
        self.assertTrue(same["matched"])
        different = audit([task], self.config, len, 0)
        self.assertFalse(different["matched"])
        self.assertEqual(same["tasks"][0]["arms"]["R"]["prompt_sha256"],
                         different["tasks"][0]["arms"]["R"]["prompt_sha256"])


if __name__ == "__main__":
    unittest.main()
