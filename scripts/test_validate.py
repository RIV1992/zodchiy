"""Run the public CLI on disposable standalone copies, without the project tree."""

import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest


ROOT = Path(__file__).resolve().parents[1]


class PackageTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory(dir=ROOT)
        self.addCleanup(temp.cleanup)
        self.base = Path(temp.name)
        self.package = self.base / "zodchiy"
        shutil.copytree(ROOT / "skills/zodchiy", self.package, symlinks=True)
        self.script = self.base / "scripts/validate.py"
        self.script.parent.mkdir()
        shutil.copyfile(ROOT / "scripts/validate.py", self.script)
        self.core = self.package / "SKILL.md"
        self.profile = self.package / "data/profiles.json"

    def check(self, error=None, *flags):
        result = subprocess.run(
            [sys.executable, "-B", self.script, "--package", self.package, *flags],
            cwd=self.base, capture_output=True, text=True, encoding="utf-8",
        )
        self.assertEqual(result.returncode, 1 if error else 0, result.stdout + result.stderr)
        self.assertIn(error or "Package checks passed", result.stdout)
        return result.stdout

    def test_isolation_repeat_and_drift(self):
        first = self.check()
        self.assertIn("99 specified opaque color pairs checked", first)
        digest = first.split("Package SHA-256: ")[1].splitlines()[0]
        self.assertEqual(first, self.check(None, "--expect-sha256", digest))
        with (self.package / "references/learning.md").open("a", encoding="utf-8") as file:
            file.write("\n")
        self.check("SHA-256 mismatch", "--expect-sha256", digest)

    def test_existing_file_outside_package(self):
        (self.base / "README.md").write_text("project", encoding="utf-8")
        with self.core.open("a", encoding="utf-8") as file:
            file.write("\n[project](%2e%2e/README.md)\n")
        self.check("Broken local link")

    def test_crlf_is_readable_but_has_its_own_digest(self):
        text = self.core.read_text(encoding="utf-8")
        self.core.write_bytes(text.encode("utf-8"))
        digest = self.check().split("Package SHA-256: ")[1].splitlines()[0]
        self.core.write_bytes(text.replace("\n", "\r\n").encode("utf-8"))
        self.check()
        self.check("SHA-256 mismatch", "--expect-sha256", digest)

    def test_an_example_link_does_not_make_a_guide_reachable(self):
        text = self.core.read_text(encoding="utf-8")
        text = text.replace("references/learning.md", "references/catalog.md")
        for example in ("`[sample](references/learning.md)`",
                        "```md\n[sample](references/learning.md)\n```"):
            with self.subTest(example=example):
                self.core.write_text(text + "\n" + example + "\n", encoding="utf-8")
                self.check("Unreachable from SKILL.md: references/learning.md")

    def test_disconnected_reference(self):
        text = self.core.read_text(encoding="utf-8")
        self.core.write_text(text.replace("references/learning.md", "references/catalog.md"),
                             encoding="utf-8")
        self.check("Unreachable from SKILL.md: references/learning.md")

    def test_inventory(self):
        extra = self.package / ".draft"
        extra.touch()
        self.check("Unexpected package entry")
        extra.unlink()
        self.profile.unlink()
        self.check("Missing package entry: data/profiles.json")
        self.profile.symlink_to(ROOT / "skills/zodchiy/data/profiles.json")
        self.check("symlink: data/profiles.json")

    def test_core_budget(self):
        text = self.core.read_text(encoding="utf-8")
        limit = text + " x" * (702 - len(text.split()))
        self.core.write_text(limit, encoding="utf-8")
        self.check()
        self.core.write_text(limit + " x", encoding="utf-8")
        self.check("Core exceeds")

    def test_description(self):
        lines = self.core.read_text(encoding="utf-8").splitlines()
        for size in (0, 1024, 1025):
            with self.subTest(size=size):
                lines[2] = 'description: "' + 'я' * size + '"'
                self.core.write_text("\n".join(lines), encoding="utf-8")
                self.check(None if size == 1024 else "quoted description")

    def test_corrupted_profiles(self):
        original = self.profile.read_text(encoding="utf-8")
        for field, value, message in (
            ("actions.primaryForeground", "{ink}", "open.primary: 1.000:1"),
            ("actions.linkDecoration", None, "action roles"),
            ("actions.link", "{missing}", "Unknown role alias"),
            ("actions.link", "{surface}", "open.link/surface: 1.000:1"),
            ("themes.open.tokens.ink", "#F7F6EE", "open.ink/canvas: 1.000:1"),
            ("themes.open.tokens.accentInk", None, "Incomplete light profile"),
            ("themes.open.tokens.accent", "blue", "Invalid sRGB HEX"),
            ("typography.mp-noto.roles.body.sizePx", 0, "positive finite sizePx"),
            ("typography.mp-noto.roles.ui.lineHeight", True, "positive finite lineHeight"),
            ("typography.mp-noto.roles.title.minPx", 100, "Invalid size range"),
            ("typography.mp-noto.fluidViewportPx.max", 320, "Invalid viewport range"),
        ):
            with self.subTest(field=field, value=value):
                data = current = json.loads(original)
                *path, key = field.split(".")
                for part in path:
                    current = current[part]
                if value is None:
                    del current[key]
                else:
                    current[key] = value
                self.profile.write_text(json.dumps(data), encoding="utf-8")
                self.check(message)

    def test_duplicate_profile_key(self):
        text = self.profile.read_text(encoding="utf-8")
        self.profile.write_text('{"actions": {},' + text[1:], encoding="utf-8")
        self.check("Duplicate profile key: actions")


if __name__ == "__main__":
    unittest.main()
