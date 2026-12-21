import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from turnsliceplanner import analyze

ROOT = Path(__file__).resolve().parents[1] / "examples"
GOOD = json.loads((ROOT / "clean.json").read_text(encoding="utf-8"))
BAD = json.loads((ROOT / "flagged.json").read_text(encoding="utf-8"))


class AcceptanceTest(unittest.TestCase):
    def test_positive(self):
        self.assertTrue(analyze(GOOD, ROOT)["ok"])

    def test_negative(self):
        self.assertFalse(analyze(BAD, ROOT)["ok"])

    def test_deterministic(self):
        self.assertEqual(analyze(GOOD, ROOT), analyze(GOOD, ROOT))

    def test_cli_positive_negative(self):
        for name, code in [("clean", 0), ("flagged", 1)]:
            with self.subTest(name=name):
                p = subprocess.run(
                    [
                        sys.executable,
                        "-m",
                        "turnsliceplanner",
                        str(ROOT / (name + ".json")),
                        "--json",
                    ],
                    capture_output=True,
                    text=True,
                )
                self.assertEqual(p.returncode, code, p.stderr)
                self.assertEqual(json.loads(p.stdout), analyze(GOOD if code == 0 else BAD, ROOT))

    def test_invalid_json(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "bad.json"
            p.write_text('{"x":1,"x":2}', encoding="utf-8")
            r = subprocess.run(
                [sys.executable, "-m", "turnsliceplanner", str(p), "--json"],
                capture_output=True,
                text=True,
            )
            self.assertEqual(r.returncode, 2)
            self.assertIn("duplicate JSON key", r.stderr)

    def test_atomic(self):
        r = analyze(GOOD, ROOT)
        self.assertEqual(r["details"]["retained"], ["latest"])
        self.assertEqual(r["summary"]["used_tokens"], 11)

    def test_pinned(self):
        self.assertEqual(analyze(BAD, ROOT)["details"]["lost_pinned"], ["old"])

    def test_largest_suffix_not_greedy_skip(self):
        x = dict(GOOD, budget=9)
        self.assertEqual(analyze(x, ROOT)["summary"]["retained_turns"], 0)

    def test_pinned_repair_requires_entire_suffix(self):
        x = {
            "budget": 5,
            "prefix": [{"id": "sys", "tokens": 2}],
            "turns": [
                {"id": "pin", "pinned": True, "messages": [{"id": "a", "tokens": 3}]},
                {"id": "middle", "messages": [{"id": "b", "tokens": 9}]},
                {"id": "latest", "messages": [{"id": "c", "tokens": 2}]},
            ],
        }
        r = analyze(x, ROOT)
        self.assertEqual(r["details"]["lost_pinned"], ["pin"])
        self.assertEqual(r["details"]["minimum_feasible_budget"], 16)
        self.assertEqual(r["details"]["additional_tokens_needed"], 11)
        self.assertTrue(analyze(dict(x, budget=16), ROOT)["ok"])

    def test_overflow_no_turns_with_zero_budget(self):
        r = analyze({"budget": 0, "prefix": [{"id": "sys", "tokens": 3}], "turns": []}, ROOT)
        self.assertFalse(r["ok"])
        self.assertEqual(r["details"]["prefix_overflow"], 3)
        self.assertEqual(r["details"]["additional_tokens_needed"], 3)

    def test_duplicate_message_across_prefix_and_turn_fails(self):
        x = dict(GOOD, prefix=[{"id": "call", "tokens": 1}])
        with self.assertRaisesRegex(ValueError, "duplicate"):
            analyze(x, ROOT)
