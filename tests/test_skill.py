"""Checks that the skill follows the Agent Skills format and that its parts fit together."""

import json
import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SKILL = ROOT / "skills" / "seo-optimizer"


def read(path):
    return path.read_text(encoding="utf-8")


class SkillTests(unittest.TestCase):
    def setUp(self):
        _, self.front, self.body = read(SKILL / "SKILL.md").split("---\n", 2)

    def field(self, name):
        return re.search(rf"^\s*{name}:\s*(.+)$", self.front, re.M).group(1).strip('"')

    def test_frontmatter(self):
        self.assertEqual(self.field("name"), SKILL.name)
        self.assertRegex(self.field("name"), r"^[a-z0-9]+(-[a-z0-9]+)*$")
        self.assertLessEqual(len(self.field("description")), 1024)
        self.assertLessEqual(len(self.field("compatibility")), 500)
        for name in ("description", "compatibility"):  # would break unquoted YAML
            self.assertNotRegex(self.field(name), r": | #")

    def test_body_is_short_enough(self):
        self.assertLess(len(self.body.splitlines()), 500)

    def test_versions_match(self):
        version = json.loads(read(ROOT / ".claude-plugin" / "plugin.json"))["version"]
        self.assertEqual(self.field("version"), version)
        self.assertIn(f"## {version} ", read(ROOT / "CHANGELOG.md"))

    def test_mentioned_files_exist_and_references_are_mentioned(self):
        for path in [SKILL / "SKILL.md", *(SKILL / "references").glob("*.md")]:
            for name in re.findall(r"\b((?:references|scripts|assets)/[\w./-]+\.\w+)", read(path)):
                self.assertTrue((SKILL / name).is_file(), f"{path.name} mentions {name}")
        for path in (SKILL / "references").glob("*.md"):
            self.assertIn(f"references/{path.name}", self.body)

    def test_relative_links_in_docs(self):
        for path in ROOT.glob("*.md"):
            for link in re.findall(r"\]\((?!https?:|#)([^)#]+)", read(path)):
                self.assertTrue((path.parent / link).exists(), f"{path.name} links to {link}")

    def test_eval_cases_are_complete(self):
        cases = [path for path in (SKILL / "evals").iterdir() if path.is_dir() and path.name != "results"]
        self.assertTrue(cases)
        for case in cases:
            with self.subTest(case.name):
                self.assertIn(f"name: {case.name}", read(case / "case.yaml"))
                self.assertTrue((case / "prompt.md").is_file())
                self.assertTrue(list((case / "graders").glob("*.md")))
                self.assertEqual((case / "files").is_dir(), (case / "place-files.sh").is_file())


if __name__ == "__main__":
    unittest.main()
