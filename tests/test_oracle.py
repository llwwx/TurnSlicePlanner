import random
import unittest
from pathlib import Path

from turnsliceplanner import analyze


class SuffixOracle(unittest.TestCase):
    def test_all_suffixes(self):
        rng = random.Random(41)
        for _ in range(100):
            sizes = [rng.randrange(0, 8) for _ in range(9)]
            budget = rng.randrange(2, 45)
            turns = [
                {"id": str(i), "messages": [{"id": "m" + str(i), "tokens": v}]}
                for i, v in enumerate(sizes)
            ]
            x = {"budget": budget, "prefix": [{"id": "s", "tokens": 2}], "turns": turns}
            a = analyze(x, Path("."))
            index = min(i for i in range(len(sizes) + 1) if 2 + sum(sizes[i:]) <= budget)
            self.assertEqual(
                a["details"]["retained_message_ids"],
                ["s"] + ["m" + str(i) for i in range(index, len(sizes))],
            )

    def test_pinned_suffix_minimum_budget_oracle(self):
        rng = random.Random(793)
        for _ in range(120):
            sizes = [rng.randrange(0, 10) for _ in range(9)]
            pins = [rng.choice([False, False, True]) for _ in sizes]
            fixed = rng.randrange(0, 10)
            budget = rng.randrange(0, 40)
            turns = [
                {
                    "id": str(i),
                    "pinned": pins[i],
                    "messages": [{"id": "m" + str(i), "tokens": v}],
                }
                for i, v in enumerate(sizes)
            ]
            feasible_costs = [
                fixed + sum(sizes[i:]) for i in range(len(sizes) + 1) if not any(pins[:i])
            ]
            need = min(feasible_costs)
            a = analyze(
                {"budget": budget, "prefix": [{"id": "s", "tokens": fixed}], "turns": turns},
                Path("."),
            )
            self.assertEqual(a["ok"], need <= budget)
            self.assertEqual(a["details"]["minimum_feasible_budget"], need)
            self.assertEqual(a["details"]["additional_tokens_needed"], max(0, need - budget))
