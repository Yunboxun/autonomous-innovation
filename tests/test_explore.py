"""Black-box tests for the method planner. No network or external packages."""
import json
import subprocess
import sys
import tempfile
import unittest
from itertools import permutations
from pathlib import Path


SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "explore.py"


class ExploreTests(unittest.TestCase):
    def cli(self, *args, status=0):
        result = subprocess.run(
            [sys.executable, "-B", str(SCRIPT), *args],
            capture_output=True, encoding="utf-8",
        )
        self.assertEqual(result.returncode, status, result.stderr)
        return result.stdout

    def plan(self, *args):
        return json.loads(self.cli("--format", "json", *args))

    def test_catalog_and_text_output(self):
        expected = [f"{group}{i:02}" for group, count in (("M", 32), ("T", 40))
                    for i in range(1, count + 1)]
        data = self.plan("--all")
        self.assertEqual(data["total"], len(expected))
        self.assertEqual([p["ids"] for p in data["paths"]], [[i] for i in expected])
        for i in expected:
            for key in ("name", "action", "family"):
                self.assertTrue(data["methods"][i][key].strip(), (i, key))
        text = self.cli("--pool", "M01")
        self.assertIn("M01", text)
        self.assertIn("第一性原理", text)

    def test_tag_relevance_diversity_and_repeatability(self):
        args = ("--tags", "发现", "--budget", "6", "--seed", "42")
        data = self.plan(*args)
        self.assertEqual(data, self.plan(*args))
        paths = data["paths"]
        self.assertEqual(len(paths), 6)
        for p in paths:
            self.assertEqual(p["matched_tags"], ["发现"])
        families = {data["methods"][p["ids"][0]]["family"] for p in paths[:3]}
        self.assertEqual(len(families), 3)

    def test_pages_preserve_order_and_prefix(self):
        pool = ("M01", "M02", "T01")
        args = ("--all", "--steps", "2", "--pool", *pool, "--limit", "4")
        first = self.plan(*args)
        self.assertEqual(first["total"], 6)
        self.assertEqual(first["next_offset"], 4)
        second = self.plan(*args, "--offset", str(first["next_offset"]))
        self.assertIsNone(second["next_offset"])
        self.assertEqual([tuple(p["ids"]) for p in first["paths"] + second["paths"]],
                         list(permutations(pool, 2)))
        fixed = self.plan(*args, "--prefix", "M01")
        self.assertEqual([p["ids"] for p in fixed["paths"]],
                         [["M01", "M02", "T01"], ["M01", "T01", "M02"]])

    def test_final_page_of_three_step_search(self):
        data = self.plan("--all", "--steps", "3", "--limit", "1", "--offset", "357839")
        self.assertEqual(data["total"], 72 * 71 * 70)
        self.assertIsNone(data["next_offset"])
        self.assertEqual([p["ids"] for p in data["paths"]], [["T40", "T39", "T38"]])

    def test_history_ranking_isolation_and_validation(self):
        pair = ["M08", "T10"]
        row = dict(context="sample", case="private-case", evidence="private-measurement",
                   lesson="private-note", path=pair, outcome="pass")
        with tempfile.TemporaryDirectory() as directory:
            history = Path(directory) / "sample.jsonl"
            args = ("--pool", *pair, "--steps", "2", "--budget", "2",
                    "--history", str(history), "--context", "sample")

            def write(*records):
                content = "".join(json.dumps(r) + "\n" for r in records)
                history.write_text(content, encoding="utf-8")

            for best in (pair, pair[::-1]):
                write(dict(row, path=best), dict(row, path=best[::-1], outcome="fail"),
                      dict(row, path=best, context="other", outcome="fail"),
                      dict(row, path=best, case="second", outcome="inconclusive"))
                data = self.plan(*args)
                self.assertNotIn("private-", json.dumps(data))
                self.assertEqual([p["ids"] for p in data["paths"]], [best, best[::-1]])
                self.assertEqual([(p["history"]["pass"], p["history"]["fail"])
                                  for p in data["paths"]], [(1, 0), (0, 1)])

            write(row, row)
            self.cli(*args, status=2)
            write(dict(row, evidence=" "))
            self.cli(*args, status=2)

    def test_invalid_options(self):
        for args in [("--offset", "1"), ("--prefix", "M01", "M02", "--steps", "2"),
                     ("--pool", "M01", "M01"), ("--prefix", "M01", "M01")]:
            with self.subTest(args=args):
                self.cli(*args, status=2)


if __name__ == "__main__":
    unittest.main()
