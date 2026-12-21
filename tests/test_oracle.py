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
