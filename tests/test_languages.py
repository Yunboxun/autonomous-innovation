"""Check the portable English interface against the original method IDs."""
import json
import subprocess
import sys
import unittest
from pathlib import Path


SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "explore.py"


def run_cli(*args):
    return subprocess.check_output(
        [sys.executable, "-B", str(SCRIPT), *args],
        cwd=SCRIPT.parent, encoding="utf-8",
    )


class LanguageTests(unittest.TestCase):
    def test_full_english_catalog(self):
        result = json.loads(run_cli("--lang", "en", "--all", "--format", "json"))
        self.assertEqual(len(result["methods"]), 72)
        self.assertNotRegex(str(result), r"[\u4e00-\u9fff]")
        self.assertEqual(result["methods"]["M01"]["name"], "First principles")
        self.assertEqual(result["methods"]["T01"]["name"], "Segmentation")
        for code, method in result["methods"].items():
            with self.subTest(code=code):
                self.assertEqual(code, method["id"])
                self.assertTrue(method["name"].strip())
                self.assertTrue(method["action"].strip())

    def test_same_ranking_and_explicit_language_override(self):
        common = ("--format", "json", "--steps", "2", "--budget", "5", "--tags")
        english = json.loads(run_cli(*common, "efficiency", "resources"))
        chinese = json.loads(run_cli(*common, "效率", "资源"))
        self.assertEqual([p["ids"] for p in english["paths"]],
                         [p["ids"] for p in chinese["paths"]])
        self.assertEqual(english["paths"][3]["kind"], "explore")
        self.assertEqual(chinese["paths"][3]["kind"], "探索")
        self.assertEqual(english, json.loads(run_cli("--lang", "en", *common, "效率", "资源")))
        self.assertEqual(chinese, json.loads(run_cli("--lang", "zh", *common, "efficiency", "resources")))

    def test_readable_pages_and_empty_result(self):
        text = run_cli("--lang", "en", "--all", "--limit", "1")
        self.assertIn("First principles", text)
        self.assertIn("--offset 1", text)
        self.assertIn("No matches", run_cli("--tags", "cost", "--pool", "T01"))
