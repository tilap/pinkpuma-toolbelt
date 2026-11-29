#!/usr/bin/env python3
"""Tests of the readme_check.py command — temp folders, no network."""

from __future__ import annotations

import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "readme_check.py"

MANIFEST = '{"name":"demo","description":"A demo.","license":"MIT"}'

BASE = """\
# demo

A demo.

## Install

```sh
npm install demo
```

## Usage

```sh
demo run
```

## Contributing

Pull requests are accepted.

## License

MIT © Jane Doe
"""

DOCS_ONLY = """\
# demo

A demo.

## Contributing

Pull requests are accepted.

## License

MIT © Jane Doe
"""

SCRIPT_RULES = {
    "section-missing": "error",
    "section-order": "error",
    "license-last": "error",
    "license-content": "error",
    "toc": "error",
    "description": "error",
    "description-manifest": "error",
    "link": "error",
    "placeholder": "error",
    "title-name": "warning",
    "manifest-description-length": "warning",
}

TOC = """\
## Table of Contents

- [Install](#install)
- [Usage](#usage)
- [Contributing](#contributing)
- [License](#license)

## Install"""


def swap(text: str, old: str, new: str) -> str:
    """Replace a fragment the text must hold, so a case cannot silently test nothing."""
    assert old in text, f"{old!r} is not in the text"
    return text.replace(old, new, 1)


def padded(text: str, count: int) -> str:
    """The same README with filler in Contributing, `count` lines long."""
    missing = count - len(text.splitlines())
    result = swap(text, "accepted.\n", "accepted.\n" + "More.\n" * missing)
    assert len(result.splitlines()) == count
    return result


class CheckerCase(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.tmp = Path(temp.name).resolve()

    def folder(self, files: dict[str, str], name: str = "demo") -> Path:
        """A new folder holding `files`, alone in its own parent."""
        root = Path(tempfile.mkdtemp(dir=self.tmp)) / name
        root.mkdir()
        for relative, content in files.items():
            path = root / relative
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(content, encoding="utf-8")
        return root

    def base(self, readme: str = BASE, manifest: str | None = MANIFEST, **files: str) -> Path:
        content = {"README.md": readme, **files}
        if manifest is not None:
            content["package.json"] = manifest
        return self.folder(content)

    def command(self, *args: str, cwd: Path | None = None) -> subprocess.CompletedProcess:
        return subprocess.run(
            [sys.executable, str(SCRIPT), *args],
            cwd=cwd or self.tmp, capture_output=True, text=True, encoding="utf-8",
        )

    def check(self, path: Path | None, cwd: Path | None = None) -> tuple[int, dict]:
        args = ["--json"] if path is None else [str(path), "--json"]
        run = self.command(*args, cwd=cwd)
        try:
            return run.returncode, json.loads(run.stdout)
        except ValueError:
            self.fail(f"no JSON (exit {run.returncode}): {run.stdout}{run.stderr}")

    def rules(self, path: Path) -> list[str]:
        """The rules reported on `path`, one per finding, sorted."""
        return sorted(f["rule"] for f in self.check(path)[1]["findings"])

    def of(self, report: dict, rule: str) -> list[dict]:
        return [f for f in report["findings"] if f["rule"] == rule]

    def snapshot(self, root: Path) -> dict[str, bytes | None]:
        return {
            str(p.relative_to(root)): p.read_bytes() if p.is_file() else None
            for p in sorted(root.rglob("*"))
        }


class SpecificationTest(CheckerCase):
    """One test per case of the specification."""

    def test_nominal(self):
        root = self.base()
        code, report = self.check(root)
        self.assertEqual((code, report["errors"], report["warnings"]), (0, 0, 0), report)
        self.assertEqual(report["status"], "checked")
        self.assertEqual(report["readme"], str(root / "README.md"))
        self.assertIsNone(report["message"])
        self.assertFalse(report["documentation_only"])
        self.assertEqual((report["findings"], report["notes"]), ([], []))
        self.assertEqual(
            sorted((r["rule"], r["severity"], r["result"]) for r in report["rules"]),
            sorted((rule, severity, "pass") for rule, severity in SCRIPT_RULES.items()),
        )

    def test_no_license(self):
        root = self.base(swap(BASE, "## License\n\nMIT © Jane Doe\n", ""))
        before = self.snapshot(root)
        code, report = self.check(root)
        self.assertEqual((code, report["errors"]), (1, 1), report)
        [finding] = report["findings"]
        self.assertEqual(set(finding), {"rule", "severity", "line", "message", "fix"})
        self.assertEqual((finding["rule"], finding["severity"]), ("section-missing", "error"))
        self.assertIsNone(finding["line"])
        self.assertIn("License", finding["message"])
        self.assertEqual(
            [r["rule"] for r in report["rules"] if r["result"] == "fail"], ["section-missing"]
        )
        self.assertEqual(self.snapshot(root), before)

    def test_near_miss(self):
        code, report = self.check(self.base(swap(BASE, "## Install", "## Installation")))
        self.assertEqual((code, report["errors"]), (1, 1), report)
        [finding] = report["findings"]
        self.assertEqual(finding["rule"], "section-missing")
        self.assertRegex(finding["fix"], r"(?i)rename.*Installation.*to.*\bInstall\b")

    def test_order(self):
        install = "## Install\n\n```sh\nnpm install demo\n```\n\n"
        readme = swap(swap(BASE, install, ""), "## Contributing", install + "## Contributing")
        self.assertEqual(self.rules(self.base(readme)), ["section-order"])

    def test_free_section(self):
        extra = "## Extra\n\nMore.\n\n"
        after = self.base(swap(BASE, "## Contributing", extra + "## Contributing"))
        self.assertEqual(self.check(after)[1]["errors"], 0)
        before = self.base(swap(BASE, "## Install", extra + "## Install"))
        self.assertEqual(self.rules(before), ["section-order"])

    def test_license_last(self):
        self.assertEqual(self.rules(self.base(BASE + "\n## Notes\n\nMore.\n")), ["license-last"])

    def test_license_content(self):
        no_owner = self.base(swap(BASE, "MIT © Jane Doe", "MIT"))
        self.assertEqual(self.rules(no_owner), ["license-content"])
        no_identifier = self.base(
            swap(BASE, "MIT © Jane Doe", "© Jane Doe"),
            manifest='{"name":"demo","description":"A demo."}',
        )
        self.assertEqual(self.rules(no_identifier), ["license-content"])

    def test_toc_bound(self):
        self.assertEqual(self.rules(self.base(padded(BASE, 99))), [])
        self.assertEqual(self.rules(self.base(padded(BASE, 100))), ["toc"])

    def test_toc_incomplete(self):
        toc = "## Table of Contents\n\n- [Install](#install)\n\n## Install"
        report = self.check(self.base(swap(BASE, "## Install", toc)))[1]
        messages = [f["message"] for f in self.of(report, "toc")]
        self.assertEqual(len(messages), len(report["findings"]), report)
        self.assertTrue(messages)
        for name in ("Usage", "Contributing", "License"):
            self.assertTrue(any(name in m for m in messages), f"{name} not named: {messages}")
        self.assertFalse(any("'Install'" in m for m in messages), messages)

    def test_toc_complete(self):
        readme = padded(swap(BASE, "## Install", TOC), 100)
        self.assertEqual(self.rules(self.base(readme)), [])

    def test_length_bound(self):
        for length, expected in ((120, []), (121, ["description"])):
            with self.subTest(length=length):
                root = self.base(swap(BASE, "A demo.", "x" * length), manifest=None)
                self.assertEqual(self.rules(root), expected)

    def test_no_description(self):
        for replacement in ("", "> A demo."):
            with self.subTest(replacement=replacement):
                root = self.base(swap(BASE, "A demo.", replacement))
                self.assertEqual(self.rules(root), ["description"])

    def test_manifest_mismatch(self):
        readme = swap(BASE, "A demo.", "Other.")
        manifests = {
            "package.json": MANIFEST,
            "pyproject.toml": '[project]\nname = "demo"\ndescription = "A demo."\n',
            "Cargo.toml": '[package]\nname = "demo"\ndescription = "A demo."\n',
        }
        for name, content in manifests.items():
            with self.subTest(manifest=name):
                root = self.folder({"README.md": readme, name: content})
                self.assertEqual(self.rules(root), ["description-manifest"])
        self.assertEqual(self.rules(self.base(readme, manifest=None)), [])

    def test_long_manifest(self):
        description = "A demo " + "x" * 142 + "."
        self.assertEqual(len(description), 150)
        manifest = json.dumps({"name": "demo", "description": description, "license": "MIT"})
        root = self.base(swap(BASE, "A demo.", description), manifest=manifest)
        before = self.snapshot(root)
        code, report = self.check(root)
        self.assertEqual((code, report["errors"], report["warnings"]), (0, 0, 1), report)
        self.assertEqual(report["findings"][0]["rule"], "manifest-description-length")
        self.assertEqual(report["findings"][0]["severity"], "warning")
        self.assertEqual(self.snapshot(root), before)

    def test_broken_links(self):
        links = (
            "[a](missing.md)\n[b](#nowhere)\n[c](Docs.md)\n[x][y]\n\n"
            "```md\n[d](gone.md)\n```\n"
        )
        readme = swap(BASE, "Pull requests are accepted.\n", links)
        report = self.check(self.base(readme, **{"docs.md": "# Docs\n"}))[1]
        self.assertEqual([f["rule"] for f in report["findings"]], ["link"] * 4, report)
        lines = readme.splitlines()
        self.assertEqual(
            sorted(lines[f["line"] - 1] for f in report["findings"]),
            sorted(["[a](missing.md)", "[b](#nowhere)", "[c](Docs.md)", "[x][y]"]),
        )

    def test_valid_links(self):
        links = (
            "[a](docs.md) [b](docs.md#set-up) [c](#install) [d](https://example.com/none)"
        )
        readme = swap(BASE, "Pull requests are accepted.", links)
        root = self.base(readme, **{"docs.md": "# Docs\n\n## Set up\n"})
        self.assertEqual(self.rules(root), [])

    def test_held_license(self):
        readme = swap(BASE, "MIT © Jane Doe", "<!-- PROJECT: license -->")
        code, report = self.check(self.base(readme))
        self.assertEqual((code, report["errors"]), (1, 1), report)
        [finding] = report["findings"]
        self.assertEqual(finding["rule"], "placeholder")
        self.assertEqual(readme.splitlines()[finding["line"] - 1], "<!-- PROJECT: license -->")

    def test_held_description(self):
        root = self.base(swap(BASE, "A demo.", "<!-- PROJECT: description -->"))
        report = self.check(root)[1]
        self.assertEqual(report["errors"], 1, report)
        self.assertEqual(report["findings"][0]["rule"], "placeholder")

    def test_marker_in_code(self):
        text = "Write `<!-- PROJECT: x -->`.\n\n```md\n<!-- PROJECT: y -->\n```"
        code, report = self.check(self.base(swap(BASE, "Pull requests are accepted.", text)))
        self.assertEqual((code, report["errors"]), (0, 0), report)

    def test_docs_only(self):
        root = self.folder({"README.md": DOCS_ONLY, "guide.md": "# Guide\n"})
        code, report = self.check(root)
        self.assertEqual((code, report["errors"]), (0, 0), report)
        self.assertTrue(report["documentation_only"])

    def test_marketplace(self):
        root = self.folder({
            "README.md": DOCS_ONLY,
            "guide.md": "# Guide\n",
            ".claude-plugin/marketplace.json": "{}\n",
        })
        report = self.check(root)[1]
        self.assertFalse(report["documentation_only"])
        self.assertEqual(report["errors"], 2, report)
        self.assertEqual([f["rule"] for f in report["findings"]], ["section-missing"] * 2)
        messages = " ".join(f["message"] for f in report["findings"])
        self.assertIn("Install", messages)
        self.assertIn("Usage", messages)

    def test_title(self):
        report = self.check(self.base(swap(BASE, "# demo", "# Something Else")))[1]
        self.assertEqual((report["errors"], report["warnings"]), (0, 1), report)
        self.assertEqual(report["findings"][0]["rule"], "title-name")
        alias = self.base(swap(BASE, "# demo", "# Something Else _(demo)_"))
        self.assertEqual(self.rules(alias), [])

    def test_unsupported(self):
        root = self.folder({"README.rst": "demo\n====\n"})
        before = self.snapshot(root)
        code, report = self.check(root)
        self.assertEqual((code, report["status"]), (2, "unsupported"), report)
        self.assertTrue(report["message"])
        self.assertEqual((report["findings"], report["rules"]), ([], []))
        self.assertEqual(self.snapshot(root), before)
        code, report = self.check(root / "README.rst")
        self.assertEqual((code, report["status"]), (2, "unsupported"), report)

    def test_missing(self):
        for files in ({}, {"README.fr.md": BASE}):
            with self.subTest(files=list(files)):
                code, report = self.check(self.folder(files))
                self.assertEqual((code, report["status"]), (2, "missing"), report)
                self.assertIsNone(report["readme"])
                self.assertTrue(report["message"])
                self.assertEqual((report["findings"], report["rules"]), ([], []))

    def test_one_readme(self):
        sub = swap(BASE, "Pull requests are accepted.", "[a](gone.md)")
        root = self.base(**{"sub/README.md": sub})
        report = self.check(root)[1]
        self.assertEqual(report["readme"], str(root / "README.md"))
        self.assertEqual(report["findings"], [], report)
        report = self.check(root / "sub" / "README.md")[1]
        self.assertEqual(report["readme"], str(root / "sub" / "README.md"))
        self.assertEqual(len(self.of(report, "link")), 1, report)

    def test_default_path(self):
        root = self.base()
        (root / ".git").mkdir()
        (root / "lib").mkdir()
        code, report = self.check(None, cwd=root / "lib")
        self.assertEqual((code, report["status"]), (0, "checked"), report)
        self.assertEqual(report["readme"], str(root / "README.md"))

    def test_text_output(self):
        root = self.base(swap(BASE, "## License\n\nMIT © Jane Doe\n", ""))
        report = self.check(root)[1]
        run = self.command(str(root))
        self.assertEqual(run.returncode, 1, run.stdout + run.stderr)
        finding, count = run.stdout.splitlines()
        for part in ("error", "README.md", "section-missing", report["findings"][0]["fix"]):
            self.assertIn(part, finding)
        self.assertIn("1 error", count)
        self.assertIn("0 warning", count)

    def test_content_before_title(self):
        self.assertEqual(self.rules(self.base("Welcome.\n\n" + BASE)), ["section-order"])

    def test_badge_place(self):
        badge = "![build](https://img.shields.io/badge/build-ok-green)"
        cases = {
            "above the title": (swap(BASE, "# demo", badge + "\n\n# demo"), ["section-order"]),
            "below the description": (
                swap(BASE, "A demo.", "A demo.\n\n" + badge), ["section-order"],
            ),
            "between": (swap(BASE, "A demo.", badge + "\n\nA demo."), []),
        }
        for name, (readme, expected) in cases.items():
            with self.subTest(name):
                report = self.check(self.base(readme))[1]
                self.assertEqual([f["rule"] for f in report["findings"]], expected, report)

    def test_banner_place(self):
        banner = "![banner](banner.png)"
        badge = "![build](https://img.shields.io/badge/build-ok-green)"
        for lines, expected in (((banner, badge), []), ((badge, banner), ["section-order"])):
            with self.subTest(first=lines[0]):
                readme = swap(BASE, "A demo.", "\n".join(lines) + "\n\nA demo.")
                root = self.base(readme, **{"banner.png": "png"})
                self.assertEqual(self.rules(root), expected)

    def test_owner_with_year(self):
        root = self.base(swap(BASE, "MIT © Jane Doe", "MIT © 2026 Jane Doe"))
        self.assertEqual(self.rules(root), [])

    def test_held_with_link(self):
        text = "<!-- PROJECT: license -->\n\nSee [the file](missing.md)."
        report = self.check(self.base(swap(BASE, "MIT © Jane Doe", text)))[1]
        self.assertEqual(report["errors"], 1, report)
        self.assertEqual(report["findings"][0]["rule"], "placeholder")

    def test_repository_name(self):
        config = (
            '[core]\n\tbare = false\n[remote "origin"]\n'
            "\turl = git@example.com:owner/demo.git\n"
        )
        files = {"README.md": BASE}
        main = self.folder({**files, ".git/config": config}, name="x")
        self.assertEqual(self.rules(main), [])

        linked = main / ".git" / "worktrees" / "y"
        linked.mkdir(parents=True)
        (linked / "commondir").write_text("../..\n", encoding="utf-8")
        worktree = self.folder({**files, ".git": f"gitdir: {linked}\n"}, name="y")
        self.assertEqual(self.rules(worktree), [])

        self.assertEqual(self.rules(self.folder(files, name="x")), ["title-name"])

    def test_bad_manifest(self):
        code, report = self.check(self.base(swap(BASE, "A demo.", "Other."), manifest="{"))
        self.assertEqual((code, report["status"]), (0, "checked"), report)
        self.assertEqual(self.of(report, "description-manifest"), [])
        self.assertTrue(any("package.json" in note for note in report["notes"]), report)


class ScenarioTest(CheckerCase):
    """Feature scenarios on example folders."""

    def test_s1_readme_without_license(self):
        readme = swap(BASE, "\n## License\n\nMIT © Jane Doe\n", "")
        root = self.base(readme, **{"src/demo.js": "console.log('demo');\n"})
        before = self.snapshot(root)
        code, report = self.check(root)
        self.assertEqual((code, report["status"]), (1, "checked"), report)
        [finding] = report["findings"]
        self.assertEqual((finding["rule"], finding["severity"]), ("section-missing", "error"))
        self.assertIn("License", finding["message"])
        self.assertEqual(self.snapshot(root), before)

    def test_s9_documentation_only_without_install_or_usage(self):
        files = {
            "README.md": DOCS_ONLY,
            "docs/guide.md": "# Guide\n",
            "docs/diagram.svg": "<svg/>\n",
            "LICENSE": "MIT License\n",
            ".gitignore": ".DS_Store\n",
        }
        code, report = self.check(self.folder(files))
        self.assertEqual((code, report["status"]), (0, "checked"), report)
        self.assertTrue(report["documentation_only"])
        self.assertEqual(self.of(report, "section-missing"), [])
        # the same README beside a source file: both sections are required
        report = self.check(self.folder({**files, "src/demo.js": "run();\n"}))[1]
        messages = [f["message"] for f in self.of(report, "section-missing")]
        self.assertEqual(
            messages, ["Missing section 'Install'.", "Missing section 'Usage'."], report
        )

    def test_s12_long_manifest_description(self):
        description = "Demo " + "word " * 28 + "tool."
        self.assertEqual(len(description), 150)
        manifest = json.dumps({"name": "demo", "description": description, "license": "MIT"})
        readme = swap(BASE, "A demo.", description)
        self.assertLess(len(readme.splitlines()), 100)
        root = self.base(readme, manifest=manifest)
        code, report = self.check(root)
        self.assertEqual((code, report["errors"], report["warnings"]), (0, 0, 1), report)
        [finding] = report["findings"]
        self.assertEqual(
            (finding["rule"], finding["severity"]), ("manifest-description-length", "warning")
        )
        self.assertEqual((root / "package.json").read_bytes(), manifest.encode())


class NotCheckedTest(CheckerCase):
    def test_unreadable_readme(self):
        root = self.folder({})
        (root / "README.md").symlink_to("README.md")  # a read that fails for any user
        for args in ((str(root),), (str(root), "--json"), (str(root / "README.md"),)):
            with self.subTest(args=args[1:]):
                run = self.command(*args)
                self.assertEqual(run.returncode, 2, run.stdout + run.stderr)
                self.assertIn("README.md", run.stderr)
                self.assertNotIn("Traceback", run.stderr)

    def test_bad_usage(self):
        for args, said in ((("--nope",), "usage:"), ((str(self.tmp / "nowhere"),), "nowhere")):
            with self.subTest(args=args):
                run = self.command(*args)
                self.assertEqual(run.returncode, 2, run.stdout + run.stderr)
                self.assertIn(said, run.stderr)
                self.assertNotIn("Traceback", run.stderr)

    def test_old_python(self):
        fake = (
            "import runpy, sys; sys.version_info = (3, 10, 0); "
            "runpy.run_path(sys.argv[1], run_name='__main__')"
        )
        run = subprocess.run(
            [sys.executable, "-c", fake, str(SCRIPT), str(self.base())],
            capture_output=True, text=True,
        )
        self.assertEqual(run.returncode, 2, run.stdout + run.stderr)
        self.assertIn("3.11", run.stderr)

    def test_status_in_text_output(self):
        run = self.command(str(self.folder({})))
        self.assertEqual(run.returncode, 2)
        [line] = run.stdout.splitlines()
        self.assertIn("missing", line)


class MarkdownTest(CheckerCase):
    """Markdown is read as GitHub renders it."""

    def with_text(self, text: str, **files: str) -> list[str]:
        """The rules reported on the base with `text` as the Contributing section."""
        return self.rules(self.base(swap(BASE, "Pull requests are accepted.", text), **files))

    def test_code_hides_links_and_headings(self):
        for block in (
            "````md\n```\n## Fake\n[a](no.md)\n```\n````",
            "~~~\n```\n[a](no.md)\n~~~",
            "> ```\n> [a](no.md)",
            "- item\n\n    ```sh\n    [a](no.md)\n    ```",
            "Text.\n\n    [a](no.md)",
            "<pre>\n[a](no.md)\n\n<a href=\"no.md\">a</a>\n</pre>",
            "Use <code>[a](no.md)</code>.",
        ):
            with self.subTest(block=block):
                self.assertEqual(self.with_text(block + "\n\n[b](gone.md)"), ["link"])

    def test_comment_opener_in_inline_code_hides_nothing(self):
        for text in (
            "Open with `<!--`.\n[a](no.md)\nClose with `-->`.",
            "``a ` <!--`` [a](no.md)",
            "\\<!-- [a](no.md)",
            "x <!-- ` --> y [a](no.md) `",
        ):
            with self.subTest(text=text):
                self.assertEqual(self.with_text(text), ["link"])
        self.assertEqual(
            self.with_text("Open with `<!--`.\n\n<!-- PROJECT: x -->"), ["placeholder"]
        )

    def test_setext_headings(self):
        readme = BASE.replace("# demo\n", "demo\n====\n")
        for name in ("Install", "Usage", "Contributing", "License"):
            readme = swap(readme, f"## {name}\n", f"{name}\n---\n")
        self.assertEqual(self.rules(self.base(readme)), [])

    def test_html_title(self):
        title = '<h1 align="center">\n  <img src="logo.png" alt="logo"><br>\n  demo\n</h1>'
        root = self.base(swap(BASE, "# demo", title), **{"logo.png": "png"})
        self.assertEqual(self.rules(root), [])

    def test_html_description(self):
        html_paragraphs = '<p>A demo.</p>\n<p>' + "More. " * 30 + "</p>"
        tagline = '<h3 align="center">Tagline</h3>\n\nA demo.'
        for description in (html_paragraphs, tagline):
            with self.subTest(description=description[:20]):
                self.assertEqual(self.rules(self.base(swap(BASE, "A demo.", description))), [])

    def test_badges_with_separators_are_not_the_description(self):
        badges = (
            "![a](https://img.shields.io/a) | ![b](https://img.shields.io/b)\n\n"
            "![c](https://img.shields.io/c) &nbsp; ·\n\n"
        )
        self.assertEqual(self.rules(self.base(swap(BASE, "A demo.", badges + "A demo."))), [])

    def test_wrapped_number_does_not_start_a_list(self):
        description = "A demo tool released in\n2019) for tests."
        root = self.base(swap(BASE, "A demo.", description), manifest=None)
        self.assertEqual(self.rules(root), [])
        long = "A demo.\n2019) " + "x" * 130
        root = self.base(swap(BASE, "A demo.", long), manifest=None)
        self.assertEqual(self.rules(root), ["description"])

    def test_marker_in_front_matter(self):
        readme = "---\ntitle: <!-- PROJECT: title -->\n---\n\n" + BASE
        self.assertEqual(self.rules(self.base(readme)), ["placeholder", "section-order"])

    def test_html_block_stays_literal_after_a_comment(self):
        text = "<div>\n<!--\nnote\n--> [a](no.md)\n</div>"
        self.assertEqual(self.with_text(text), [])

    def test_attribute_values_are_not_attributes(self):
        text = '<img title="set src=no.png or href=no.md" src="logo.png">'
        self.assertEqual(self.with_text(text, **{"logo.png": "png"}), [])

    def test_reference_links(self):
        text = (
            "[a][One] [two][] [c][three] array[0][1]\n\n- [ ] task [x]\n\n"
            '[one]: docs.md "Title"\n[two]: <my docs.md>\n[three]:\n  docs.md#docs'
        )
        files = {"docs.md": "# Docs\n", "my docs.md": "x"}
        self.assertEqual(self.with_text(text, **files), [])
        self.assertEqual(self.with_text("[a][one] [one]\n\n[one]: gone.md"), ["link"] * 2)

    def test_spaces_and_parentheses(self):
        text = "[a](<my file.md>) [b](my%20file.md) [c](file_(1).md) [d](file_(1).md (t))"
        files = {"my file.md": "x", "file_(1).md": "x"}
        self.assertEqual(self.with_text(text, **files), [])
        self.assertEqual(self.with_text("[a](<no file.md>) [b](file_(2).md)"), ["link"] * 2)

    def test_anchors(self):
        text = (
            "### Éléments\n### 🚀 Go\n### API (v2) `x.y` & __init__\n### Notes\n### Notes\n\n"
            "[a](#%C3%A9l%C3%A9ments) [b](#-go) [c](#api-v2-xy--init) [d](#notes-1) [e](#top)"
        )
        self.assertEqual(self.with_text(text), [])

    def test_definition_is_not_a_mention(self):
        readme = swap(BASE, "# demo", "# Other")
        readme = swap(readme, "A demo.", "A demo.\n\n[home]: https://example.com/demo")
        self.assertEqual(self.rules(self.base(readme)), ["title-name"])

    def test_folder_without_a_usable_name(self):
        root = self.folder({"README.md": BASE}, name="---")
        self.assertEqual(self.check(root)[1]["errors"], 0)


class ProjectVerdictTest(CheckerCase):
    def test_marker_above_the_badges_is_not_the_short_description(self):
        badge = "![build](https://img.shields.io/badge/build-passing-green)"
        readme = swap(BASE, "A demo.", f"<!-- PROJECT: banner -->\n\n{badge}\n\nA demo.")
        report = self.check(self.base(readme))[1]
        self.assertEqual([f["rule"] for f in report["findings"]], ["placeholder"], report)
        # the description after the badges is still checked
        wrong = swap(readme, "A demo.", "Other.")
        report = self.check(self.base(wrong))[1]
        self.assertEqual(len(self.of(report, "description-manifest")), 1, report)

    def test_copyright_in_a_sentence_names_no_owner(self):
        readme = swap(
            BASE, "MIT © Jane Doe",
            "MIT. Copyright and related rights are described in the file.",
        )
        report = self.check(self.base(readme))[1]
        self.assertEqual(len(self.of(report, "license-content")), 1, report)
        for owner in ("Copyright Jane Doe", "Copyright 2026 de Vries", "Copyright (c) bell hooks"):
            report = self.check(self.base(swap(BASE, "MIT © Jane Doe", f"MIT. {owner}")))[1]
            self.assertEqual(self.of(report, "license-content"), [], owner)

    def test_relative_link_leaving_the_repository_is_not_checked(self):
        readme = swap(
            BASE, "Pull requests are accepted.",
            "See the [issues](../../issues) and [guide](docs/../missing.md).",
        )
        root = self.base(readme)
        (root / ".git").mkdir()
        [finding] = self.of(self.check(root)[1], "link")
        self.assertIn("missing.md", finding["message"])

    def test_marker_followed_by_a_screenshot_holds_the_short_description(self):
        badge = "![build](https://img.shields.io/badge/build-passing-green)"
        marker = "<!-- PROJECT: description -->"
        for block in (
            f"{marker}\n\n![shot](shot.png)",
            f"{badge}\n\n{marker}\n\n![shot](shot.png)",
            f"{marker}\n\n![shot](shot.png)\n\nA longer text about it.",
        ):
            root = self.base(swap(BASE, "A demo.", block), **{"shot.png": ""})
            report = self.check(root)[1]
            self.assertEqual([f["rule"] for f in report["findings"]], ["placeholder"], block)

    def test_without_a_repository_every_local_link_is_checked(self):
        readme = swap(BASE, "Pull requests are accepted.", "See [the guide](../missing.md).")
        root = self.base(readme)
        [finding] = self.of(self.check(root)[1], "link")
        self.assertIn("../missing.md", finding["message"])

    def test_marker_naming_the_banner_does_not_hold_the_short_description(self):
        badge = "![build](https://img.shields.io/badge/build-passing-green)"
        for marker in (
            "<!-- PROJECT: banner -->",
            "<!-- PROJECT: logo -->",
            "<!--\nPROJECT: banner\n-->",
            "<!-- PROJECT: add the project\nlogo here -->",
        ):
            for banner in ("![logo](logo.png)", '<p><img src="logo.png"></p>'):
                readme = swap(BASE, "A demo.", f"{marker}\n\n{banner}\n\nOther.")
                report = self.check(self.base(readme, **{"logo.png": ""}))[1]
                self.assertEqual(
                    sorted(f["rule"] for f in report["findings"]),
                    ["description-manifest", "placeholder"], (marker, banner, report),
                )
        readme = swap(
            BASE, "A demo.",
            f"{badge}\n\n<!-- PROJECT: banner -->\n\n![logo](logo.png)\n\nA demo.",
        )
        report = self.check(self.base(readme, **{"logo.png": ""}))[1]
        self.assertEqual(
            sorted(f["rule"] for f in report["findings"]), ["placeholder", "section-order"], report
        )

    def test_only_the_marker_text_names_the_banner(self):
        marker = "<!-- PROJECT: description --> <!-- banner -->"
        root = self.base(
            swap(BASE, "A demo.", f"{marker}\n\n![shot](shot.png)"), **{"shot.png": ""}
        )
        report = self.check(root)[1]
        self.assertEqual([f["rule"] for f in report["findings"]], ["placeholder"], report)


if __name__ == "__main__":
    unittest.main()
