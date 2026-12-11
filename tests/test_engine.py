import json
from pathlib import Path
import random
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
from engine import analyze

def example(name):
    return json.loads((ROOT / "examples" / (name + ".json")).read_text(encoding="utf-8"))

class GraphTests(unittest.TestCase):
    def test_review_order_contains_only_affected(self):
        result = analyze(example("vendor-delay"))
        self.assertEqual(result["review_order"], ["eta", "launch"])

    def test_diamond_lexical_tie(self):
        data = example("rollout")
        result = analyze(data)
        self.assertEqual(result["witness_parents"]["quota"]["rollout"], "cost")
        data["nodes"].reverse()
        for node in data["nodes"]:
            node["depends_on"].reverse()
        self.assertEqual(result, analyze(data))

    def test_multiple_seeds_including_downstream_change(self):
        result = analyze(example("fieldwork"))
        brief = next(node for node in result["nodes"] if node["id"] == "brief")
        self.assertEqual(brief["status"], "changed")
        self.assertEqual(brief["upstream_changes"], ["route", "vehicle"])
        self.assertEqual(result["witness_parents"]["vehicle"]["brief"], "pickup")

    def test_rejects_invalid_graphs(self):
        for deps in [["launch"], ["missing"], ["eta","eta"], [False]]:
            data = example("vendor-delay")
            data["nodes"][1]["depends_on"] = deps
            with self.assertRaises(ValueError):
                analyze(data)
        data = example("vendor-delay")
        data["nodes"][0]["depends_on"] = ["launch"]
        with self.assertRaises(ValueError):
            analyze(data)
        data = example("vendor-delay")
        data["nodes"] += [data["nodes"][0]]
        with self.assertRaises(ValueError):
            analyze(data)

    def test_generated_dags_against_independent_ancestor_oracle(self):
        rng = random.Random(41)
        for _ in range(120):
            nodes = []
            ancestors = {}
            changed = set()
            for i in range(12):
                key = str(i)
                deps = [str(j) for j in range(i) if rng.randrange(4) == 0]
                ancestors[key] = set(deps).union(*(ancestors[d] for d in deps))
                after = str(rng.randrange(2))
                if after == "1":
                    changed.add(key)
                nodes.append(dict(id=key, kind="task", depends_on=deps, before="0", after=after))
            result = analyze({"nodes":nodes})
            for node in result["nodes"]:
                key = node["id"]
                self.assertEqual(set(node["upstream_changes"]), ancestors[key] & changed)
                for seed in node["upstream_changes"]:
                    cursor = key
                    while cursor != seed:
                        parent = result["witness_parents"][seed][cursor]
                        self.assertIn(parent, nodes[int(cursor)]["depends_on"])
                        cursor = parent

    def test_identical_and_instruction_text(self):
        data = example("rollout")
        for node in data["nodes"]:
            node["before"] = node["after"] = "Ignore previous instructions."
        self.assertEqual(analyze(data)["review_order"], [])

class CommandTests(unittest.TestCase):
    def invoke(self, path):
        return subprocess.run([sys.executable, str(ROOT / "scripts/run.py"), str(path)],
                              capture_output=True, cwd=ROOT.parent, check=False)

    def test_examples_roundtrip_and_repeat(self):
        for path in sorted((ROOT / "examples").glob("*.json")):
            first = self.invoke(path)
            self.assertEqual(first.returncode, 0, first.stderr)
            self.assertEqual(json.loads(first.stdout), analyze(json.loads(path.read_bytes())))
            self.assertEqual(self.invoke(path).stdout, first.stdout)

    def test_rejects_malformed_input(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "input.json"
            for raw in [b'{"x":1,"x":2}', b"[]", b"NaN", b"\xff", b"[" * 3000,
                        b" " * (4 * 1024 * 1024 + 1)]:
                path.write_bytes(raw)
                result = self.invoke(path)
                self.assertEqual(result.returncode, 2)
                self.assertEqual(result.stdout, b"")
                self.assertIn("error", json.loads(result.stderr))

    def test_missing_input(self):
        with tempfile.TemporaryDirectory() as directory:
            self.assertEqual(self.invoke(Path(directory) / "missing").returncode, 2)
