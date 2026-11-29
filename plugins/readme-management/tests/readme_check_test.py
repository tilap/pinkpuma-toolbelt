#!/usr/bin/env python3
"""Tests for scripts/readme_check.py. Run: python3 tests/readme_check_test.py"""

from __future__ import annotations

import contextlib
import io
import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))

import readme_check  # noqa: E402

VALID = """\
# demo

Turns a demo into a result.

## Install

```sh
npm install demo
```

## Usage

```sh
demo run
```

## Contributing

Open an issue. Pull requests are accepted.

## License

[MIT](LICENSE) © Someone
"""


class ReadmeCheckTest(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name).resolve() / "demo"
        self.root.mkdir()
        self.write("LICENSE", "MIT")

    def write(self, name: str, content: str):
        path = self.root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content, encoding="utf-8")

    def findings(self, readme: str = VALID, **options):
        self.write("README.md", readme)
        return readme_check.check(self.root, **options)[1]

    def rules(self, readme: str = VALID, **options):
        return [f.rule for f in self.findings(readme, **options)]

    def test_valid_readme_has_no_finding(self):
        self.assertEqual(self.findings(), [])

    def test_missing_readme(self):
        self.assertEqual([f.rule for f in readme_check.check(self.root)[1]], ["missing"])

    def test_wrong_filename_case(self):
        self.write("readme.md", VALID)
        self.assertEqual([f.rule for f in readme_check.check(self.root)[1]], ["filename"])

    def test_title_missing_or_preceded(self):
        self.assertIn("title", self.rules(VALID.replace("# demo\n", "")))
        self.assertIn("title", self.rules("Welcome.\n\n" + VALID))

    def test_title_html_and_badges(self):
        readme = VALID.replace(
            "# demo\n",
            '<h1 align="center">demo</h1>\n\n[![ci](https://x/y.svg)](https://x)\n',
        )
        self.assertEqual(self.findings(readme), [])

    def test_title_name_mismatch_and_alias(self):
        self.assertIn("title-name", self.rules(VALID.replace("# demo", "# Other")))
        self.assertEqual(self.rules(VALID.replace("# demo", "# Other _(demo)_")), [])

    def test_description_rules(self):
        line = "Turns a demo into a result."
        for replacement in ("", "> " + line, line + "\nSecond line.", "x" * 120):
            with self.subTest(replacement=replacement):
                self.assertIn("description", self.rules(VALID.replace(line, replacement)))

    def test_description_matches_manifest(self):
        self.write("package.json", json.dumps({"name": "demo", "description": "Something else."}))
        self.assertEqual(self.rules(), ["description-manifest"])

    def test_required_sections_and_docs_only(self):
        readme = "# demo\n\nNotes.\n\n## Contributing\n\nYes.\n\n## License\n\nMIT\n"
        self.assertEqual(self.rules(readme), ["section-missing", "section-missing"])
        self.assertEqual(self.rules(readme, docs_only=True), [])

    def test_near_miss_title_is_not_reported_missing(self):
        self.assertEqual(self.rules(VALID.replace("## Install", "## Installation")), ["section-title"])

    def test_order_reports_the_misplaced_section_once(self):
        readme = VALID.replace("## Install", "## Features\n\nMany.\n\n## Install")
        found = self.findings(readme)
        self.assertEqual([f.rule for f in found], ["section-order"])
        self.assertIn("'Features' must come after 'Usage'", found[0].message)

    def test_license_must_be_last(self):
        self.assertIn("section-order", self.rules(VALID + "\n## Extra\n\nMore.\n"))

    def test_security_early_or_among_extras(self):
        early = VALID.replace("## Install", "## Security\n\nCare.\n\n## Install")
        late = VALID.replace("## Contributing", "## Security\n\nCare.\n\n## Contributing")
        self.assertEqual(self.rules(early), [])
        self.assertEqual(self.rules(late), [])

    def test_install_needs_code(self):
        readme = VALID.replace("```sh\nnpm install demo\n```", "Install it.")
        self.assertEqual(self.rules(readme), ["section-code"])

    def test_headings_inside_code_are_ignored(self):
        readme = VALID.replace("demo run", "## Not a section")
        self.assertEqual(self.rules(readme), [])

    def test_toc_required_when_long_and_must_link_sections(self):
        long = VALID.replace("Open an issue.", "Open an issue.\n" + "\nMore.\n" * 60)
        self.assertEqual(self.rules(long), ["toc"])
        toc = (
            "## Table of Contents\n\n- [Install](#install)\n- [Usage](#usage)\n"
            "- [Contributing](#contributing)\n\n## Install"
        )
        found = self.findings(long.replace("## Install", toc))
        self.assertEqual([f.rule for f in found], ["toc"])
        self.assertIn("'License'", found[0].message)

    def test_license_matches_manifest(self):
        self.write("package.json", json.dumps({"name": "demo", "license": "Apache-2.0"}))
        self.assertEqual(self.rules(), ["license"])
        self.assertEqual(self.rules(VALID.replace("[MIT](LICENSE)", "Apache 2.0")), [])

    def test_broken_links_and_anchors(self):
        self.write("docs/guide.md", "# Guide\n\n## Set up\n")
        good = "[a](docs/guide.md#set-up) [b](/LICENSE) [c](#usage) [d](https://x) <docs>"
        self.assertEqual(self.rules(VALID.replace("Open an issue.", good)), [])
        for bad, rule in (
            ("[a](docs/none.md)", "broken-link"),
            ("[a](license)", "broken-link"),
            ('<img src="logo.png">', "broken-link"),
            ("[a][nowhere]", "broken-link"),
            ("[a](#nowhere)", "broken-anchor"),
            ("[a](docs/guide.md#nowhere)", "broken-anchor"),
        ):
            with self.subTest(bad=bad):
                self.assertEqual(self.rules(VALID.replace("Open an issue.", bad)), [rule])

    def test_links_in_code_and_comments_are_ignored(self):
        text = "`[a](none.md)` <!-- [b](none.md) -->"
        self.assertEqual(self.rules(VALID.replace("Open an issue.", text)), [])

    def test_duplicate_headings_get_numbered_anchors(self):
        readme = VALID.replace("Open an issue.", "### Notes\n\n### Notes\n\n[a](#notes-1)")
        self.assertEqual(self.rules(readme), [])

    def test_placeholders(self):
        self.assertEqual(self.rules(VALID.replace("Open an issue.", "TODO {{NAME}}")), ["placeholder"])

    def test_unknown_script(self):
        self.write("package.json", json.dumps({"name": "demo", "scripts": {"build": "x"}}))
        readme = VALID.replace("demo run", "npm run build\npnpm run test:unit")
        found = self.findings(readme)
        self.assertEqual([f.rule for f in found], ["unknown-script"])
        self.assertIn("'test:unit'", found[0].message)

    def test_invalid_manifest_is_reported(self):
        self.write("package.json", "{")
        self.assertEqual(self.rules(), ["manifest"])

    def test_exit_codes_and_json(self):
        self.write("README.md", VALID)
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            self.assertEqual(readme_check.main(["--project", str(self.root), "--json"]), 0)
        self.assertEqual(json.loads(out.getvalue())["errors"], 0)
        self.write("README.md", "nothing\n")
        with contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(readme_check.main(["--project", str(self.root)]), 1)
        with contextlib.redirect_stderr(io.StringIO()):
            self.assertEqual(readme_check.main(["--project", str(self.root / "none")]), 2)


if __name__ == "__main__":
    unittest.main()
