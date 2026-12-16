"""Keep the copyable public exercises faithful to their versioned inputs."""
import json
from pathlib import Path
import re
import unittest

ROOT = Path(__file__).resolve().parents[1]
DEMO = ROOT / "demonstrations/06-relational-composition"


def read(path):
    return (ROOT / path).read_text(encoding="utf-8")


def blocks(path, language="text"):
    return re.findall(r"^```" + language + r"\n(.*?)\n```$", read(path), re.M | re.S)


class ShowcaseTests(unittest.TestCase):
    def test_try_page_preserves_conditions_and_reveals_one_stage_at_a_time(self):
        sections = read(DEMO / "practice.md").split("\n## ")
        stages = [section.partition("\n")[2].strip() for section in sections[1:5]]
        messages = blocks(DEMO / "try.md")
        config = json.loads(read("experiments/configurations/pilot-v0.1.json"))
        labels = re.findall(r"<summary>([ABCD]) ·", read(DEMO / "try.md"))
        self.assertCountEqual(labels, "ABCD")
        self.assertEqual(len(messages), 8)
        for arm, message in zip(labels, messages):
            self.assertEqual(message, config["conditions"][arm].strip() + "\n\n" + stages[0])
        self.assertEqual(messages[4:6], stages[1:3])
        self.assertIn("Return only the procedure", messages[6])
        self.assertEqual(messages[7], stages[3])

    def test_calibration_matches_the_public_benchmark(self):
        task, = json.loads(read("benchmarks/development/tasks.json"))["tasks"]
        key = json.loads(read("benchmarks/verification/rubrics.json"))["tasks"][task["id"]]
        self.assertEqual(blocks("QUICKSTART.md"), [
            task["prompt"], read("cognition/activation.md").strip() + "\n\n" + task["prompt"]
        ])
        result, = blocks("QUICKSTART.md", "json")
        self.assertEqual(json.loads(result), key["expected"])

    def test_architecture_diagram_matches_the_routing_edges(self):
        spec = json.loads(read("cognition/sce-demonstrator-v0.1.json"))
        for page in ("README.md", "cognition/architecture.md"):
            diagram, = blocks(page, "mermaid")
            names = {node: label.lower() for node, label in re.findall(r"(\w+)\[(\w+)\]", diagram)}
            arrows = re.findall(r"^ +(\w+)(?:\[\w+\])? -->(?:\|[^|]+\|)? (\w+)", diagram, re.M)
            edges = [(names[a], names[b]) for a, b in arrows]
            self.assertCountEqual(edges, [(r["from"], r["to"]) for r in spec["routing"]])

    def test_relative_markdown_links_exist(self):
        for path in ROOT.rglob("*.md"):
            if ".git" in path.parts:
                continue
            for target in re.findall(r"\]\(([^) ]+)\)", read(path)):
                if target.startswith(("https://", "http://", "#")):
                    continue
                dest = (path.parent / target.split("#", 1)[0]).resolve()
                self.assertTrue(dest.is_relative_to(ROOT) and dest.is_file(), (path, target))
