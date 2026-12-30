"""Regression cases for dependencies."""

import io
import json
import random
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path
from tempfile import TemporaryDirectory

import turnsliceplanner as tool

EXAMPLES = Path(__file__).resolve().parents[1] / "examples"


def load(name="dependencies"):
    return json.loads((EXAMPLES / (name + ".json")).read_text(encoding="utf8"))


def check(**changes):
    return tool.analyze({**load(), **changes}, EXAMPLES)


class DependenciesTest(unittest.TestCase):
    def test_example_and_cli(self):
        payload = load()
        expected = load("dependencies.report")
        self.assertEqual(tool.analyze(payload, EXAMPLES), expected)
        self.assertEqual(payload, load())
        output = io.StringIO()
        with redirect_stdout(output):
            self.assertEqual(tool.main([str(EXAMPLES / "dependencies.json"), "--json"]), 1)
        self.assertEqual(json.loads(output.getvalue()), expected)

    def test_unrepresentable_input(self):
        with TemporaryDirectory() as directory:
            path = Path(directory) / "input.json"
            for invalid in ("1e999", "[" * 10000 + "0" + "]" * 10000):
                path.write_text(
                    json.dumps(load())[:-1] + ', "extra":' + invalid + "}", encoding="utf8"
                )
                stderr, stdout = io.StringIO(), io.StringIO()
                with redirect_stdout(stdout), redirect_stderr(stderr):
                    self.assertEqual(tool.main([str(path), "--json"]), 2)
                self.assertFalse(stdout.getvalue())
                self.assertIn("input error:", stderr.getvalue())

    def test_pinned_prerequisite_budget(self):
        result = check()
        self.assertEqual(result["details"]["minimum_feasible_budget"], 16)
        self.assertEqual(result["details"]["dependency_drops"], ["latest"])
        self.assertEqual(result["details"]["additional_tokens_needed"], 5)
        self.assertEqual(result["summary"]["used_tokens"], 3)
        self.assertTrue(check(budget=16)["ok"])

    def test_transitive_dependency_and_later_independent_turn(self):
        turns = [
            dict(id=str(i), messages=[dict(id=f"m{i}", tokens=1)], depends_on=deps)
            for i, deps in enumerate([[], ["0"], ["1"], []])
        ]
        self.assertEqual(check(turns=turns, budget=6)["details"]["retained"], ["3"])
        self.assertEqual(check(turns=turns, budget=7)["details"]["retained"], ["0", "1", "2", "3"])

    def test_random_suffix_oracle(self):
        rng = random.Random(83)
        for _ in range(100):
            turns = [
                dict(
                    id=str(i),
                    pinned=rng.choice([False, True]),
                    depends_on=[str(j) for j in range(i) if rng.random() < 0.3],
                    messages=[dict(id=f"m{i}", tokens=rng.randrange(5))],
                )
                for i in range(6)
            ]
            budget = rng.randrange(3, 25)
            costs = {
                i: 3 + sum(t["messages"][0]["tokens"] for t in turns[i:])
                for i in range(7)
                if all(int(d) >= i for t in turns[i:] for d in t["depends_on"])
            }
            start = min(i for i, cost in costs.items() if cost <= budget)
            minimum = min(
                cost for i, cost in costs.items() if not any(t["pinned"] for t in turns[:i])
            )
            result = check(turns=turns, budget=budget)
            self.assertEqual(result["details"]["minimum_feasible_budget"], minimum)
            self.assertEqual(result["summary"]["dropped_turns"], start)
            self.assertEqual(result["ok"], minimum <= budget)

    def test_invalid_references(self):
        for deps in (None, ["old", "old"], ["later"], ["latest"], [True]):
            turns = load()["turns"]
            turns[1]["depends_on"] = deps
            with self.assertRaisesRegex(ValueError, "depends_on"):
                check(turns=turns)
