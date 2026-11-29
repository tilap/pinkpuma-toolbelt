#!/usr/bin/env python3
"""README checker.

Reports the rules of ``../CONVENTIONS.md`` that a machine can decide: structure,
section order, the short description, local links and anchors, the license
statement, and ``run`` commands naming a script that does not exist.

Whether the README tells the truth about the code is left to the reader.

Stdlib only. Deterministic. Reads files, never writes, never uses the network.

Exit code: 0 when there is no error, 1 when there is at least one, 2 when the
check cannot run.
"""

from __future__ import annotations

import argparse
import html
import json
import os
import re
import sys
from dataclasses import asdict, dataclass
from pathlib import Path
from urllib.parse import unquote

# Rank of each standard section; a README lists them in increasing rank.
RANKS = {
    "table of contents": 1,
    "security": 2,
    "background": 3,
    "install": 4,
    "usage": 5,
    "api": 7,
    "maintainer": 8,
    "maintainers": 8,
    "thanks": 9,
    "credits": 9,
    "acknowledgements": 9,
    "contributing": 10,
    "license": 11,
}
EXTRA_RANK = 6  # any other section sits between Usage and API

# Near misses: reported as a wrong title instead of a missing section.
ALIASES = {
    "installation": "install",
    "installing": "install",
    "contribute": "contributing",
    "contribution": "contributing",
    "contributions": "contributing",
    "licence": "license",
}

TOC_MIN_LINES = 100
DESCRIPTION_LIMIT = 120

FENCE_RE = re.compile(r"^ {0,3}(`{3,}|~{3,})(.*)$")
ATX_RE = re.compile(r"^ {0,3}(#{1,6})(?:[ \t]+(.*?))?(?:[ \t]+#+)?[ \t]*$")
SETEXT_RE = re.compile(r"^ {0,3}(=+|-+)[ \t]*$")
HTML_H1_RE = re.compile(r"<h1\b[^>]*>(.*?)</h1>", re.I | re.S)
INLINE_CODE_RE = re.compile(r"(`+)(?:.+?)\1")
INLINE_LINK_RE = re.compile(
    r"\]\(\s*(<[^>]*>|(?:[^()\s]|\([^()\s]*\))*)(?:\s+(?:\"[^\"]*\"|'[^']*'))?\s*\)"
)
REF_DEF_RE = re.compile(r"^ {0,3}\[([^\]^][^\]]*)\]:\s*(<[^>]*>|\S+)")
REF_USE_RE = re.compile(r"\[([^\[\]]+)\]\[([^\[\]]*)\]")
HTML_LINK_RE = re.compile(r"<(?:a|img|source)\b[^>]*?\b(?:href|src|srcset)\s*=\s*[\"']([^\"']+)[\"']", re.I)
HTML_ANCHOR_RE = re.compile(r"<[a-z][^>]*?\b(?:id|name)\s*=\s*[\"']([^\"']+)[\"']", re.I)
SCHEME_RE = re.compile(r"^(?:[a-z][a-z0-9+.\-]*:|//)", re.I)
IMAGE_RE = r"!\[[^\]]*\](?:\([^)]*\)|\[[^\]]*\])"
BADGE_LINE_RE = re.compile(
    rf"^(?:\s*(?:\[{IMAGE_RE}\](?:\([^)]*\)|\[[^\]]*\])|{IMAGE_RE}))+\s*$"
)
HTML_ONLY_LINE_RE = re.compile(r"^\s*(?:</?[a-z][^>]*>\s*)+$", re.I)
PLACEHOLDER_RE = re.compile(r"\bTODO\b|\bTBD\b|\{\{\s*[A-Za-z0-9_]+\s*\}\}|(?i:lorem ipsum)")
RUN_RE = re.compile(r"\b(?:npm|pnpm|yarn|bun) run (?![-<$\[{])([A-Za-z0-9_:.\-]+)")


@dataclass
class Finding:
    rule: str
    severity: str  # "error" | "warning"
    line: int | None
    message: str


@dataclass
class Heading:
    level: int
    text: str
    line: int  # index of the first line of the heading
    end: int  # index of the first line after it


@dataclass
class Document:
    lines: list[str]  # source lines
    prose: list[str]  # same, with comments, front matter and code blanked
    code: set[int]  # indexes of the lines that belong to a code block
    headings: list[Heading]


# --------------------------------------------------------------------------- #
# Markdown reading
# --------------------------------------------------------------------------- #

def parse(source: str) -> Document:
    source = re.sub(r"<!--.*?-->", lambda m: "\n" * m.group().count("\n"), source, flags=re.S)
    lines = source.splitlines()
    prose = list(lines)
    code: set[int] = set()

    start = 0
    if lines and lines[0].strip() == "---":
        for i in range(1, len(lines)):
            if lines[i].strip() in ("---", "..."):
                prose[: i + 1] = [""] * (i + 1)
                start = i + 1
                break

    fence = None
    for i in range(start, len(lines)):
        match = FENCE_RE.match(lines[i])
        if fence:
            code.add(i)
            prose[i] = ""
            if match and match[1][0] == fence[0] and len(match[1]) >= len(fence) and not match[2].strip():
                fence = None
        elif match and not (match[1][0] == "`" and "`" in match[2]):
            fence = match[1]
            code.add(i)
            prose[i] = ""
        elif re.match(r"^(?: {4}|\t)\s*\S", lines[i]) and (
            i == 0 or i - 1 in code or not lines[i - 1].strip()
        ) and not _in_list(lines, i):
            code.add(i)
            prose[i] = ""

    headings: list[Heading] = []
    for i, line in enumerate(prose):
        atx = ATX_RE.match(line)
        if atx:
            headings.append(Heading(len(atx[1]), (atx[2] or "").strip(), i, i + 1))
            continue
        under = SETEXT_RE.match(line)
        if under and i > 0 and prose[i - 1].strip() and (i == 1 or not prose[i - 2].strip()):
            above = prose[i - 1]
            if not ATX_RE.match(above) and not re.match(r"^\s*(?:[-*+>|]|\d+\.)", above):
                level = 1 if under[1][0] == "=" else 2
                headings.append(Heading(level, above.strip(), i - 1, i + 1))

    joined = "\n".join(prose)
    for match in HTML_H1_RE.finditer(joined):
        first = joined.count("\n", 0, match.start())
        last = joined.count("\n", 0, match.end())
        text = " ".join(re.sub(r"<[^>]+>", " ", match[1]).split())
        headings.append(Heading(1, text, first, last + 1))
    headings.sort(key=lambda h: h.line)
    return Document(lines, prose, code, headings)


def _in_list(lines: list[str], index: int) -> bool:
    """True when an indented line continues a list item instead of opening code."""
    for i in range(index - 1, -1, -1):
        if lines[i].strip() and not lines[i].startswith((" ", "\t")):
            return bool(re.match(r"^(?:[-*+]|\d+[.)])\s", lines[i]))
    return False


def plain(text: str) -> str:
    """Heading or paragraph text as a reader sees it."""
    text = re.sub(r"!\[([^\]]*)\]\([^)]*\)", r"\1", text)
    text = re.sub(r"\[([^\]]*)\](?:\([^)]*\)|\[[^\]]*\])", r"\1", text)
    text = re.sub(r"<[^>]+>", "", text)
    text = text.replace("`", "").replace("*", "")
    text = re.sub(r"(?<!\w)_+|_+(?!\w)", "", text)
    return html.unescape(text).strip()


def slug(text: str) -> str:
    """Anchor GitHub gives a heading."""
    kept = re.sub(r"[^\w\- ]", "", plain(text).lower())
    return kept.replace(" ", "-")


def anchors(doc: Document) -> set[str]:
    found: set[str] = set()
    seen: dict[str, int] = {}
    for heading in doc.headings:
        base = slug(heading.text)
        count = seen.get(base, 0)
        seen[base] = count + 1
        found.add(base if count == 0 else f"{base}-{count}")
    for line in doc.prose:
        found.update(HTML_ANCHOR_RE.findall(line))
    return found


def links(doc: Document):
    """Yield (line index, target) for every link and image outside code."""
    for i, line in enumerate(doc.prose):
        text = INLINE_CODE_RE.sub("`code`", line)
        definition = REF_DEF_RE.match(text)
        if definition:
            yield i, definition[2].strip("<>")
            continue
        for match in INLINE_LINK_RE.finditer(text):
            yield i, match[1].strip("<>")
        for match in HTML_LINK_RE.finditer(text):
            yield i, match[1].split()[0]


# --------------------------------------------------------------------------- #
# Rules
# --------------------------------------------------------------------------- #

class Checker:
    def __init__(self, project: Path, readme: Path, docs_only: bool):
        self.project = project
        self.readme = readme
        self.docs_only = docs_only
        self.findings: list[Finding] = []
        self.doc = parse(readme.read_text(encoding="utf-8-sig", errors="replace"))
        self.root = next(
            (p for p in (project, *project.parents) if (p / ".git").exists()), project
        )
        self.manifest = self._read_manifest()

    def add(self, rule: str, severity: str, line: int | None, message: str) -> None:
        self.findings.append(Finding(rule, severity, None if line is None else line + 1, message))

    def run(self) -> list[Finding]:
        title = self.check_title()
        sections = [h for h in self.doc.headings if h.level == 2]
        if title:
            self.check_description(title, sections)
        self.check_sections(sections)
        self.check_toc(sections)
        self.check_license(sections)
        self.check_links()
        self.check_placeholders()
        self.check_commands()
        return sorted(self.findings, key=lambda f: (f.severity != "error", f.line or 0, f.rule))

    def _read_manifest(self) -> dict:
        path = self.project / "package.json"
        if not path.is_file():
            return {}
        try:
            data = json.loads(path.read_text(encoding="utf-8-sig"))
        except (OSError, ValueError) as error:
            self.add("manifest", "error", None, f"package.json cannot be read: {error}")
            return {}
        return data if isinstance(data, dict) else {}

    def check_title(self) -> Heading | None:
        title = next((h for h in self.doc.headings if h.level == 1), None)
        if title is None:
            self.add("title", "error", None, "no level-one title")
            return None
        before = [
            line for line in self.doc.prose[: title.line]
            if line.strip() and not HTML_ONLY_LINE_RE.match(line) and not BADGE_LINE_RE.match(line)
        ]
        if before or any(i < title.line for i in self.doc.code):
            self.add("title", "error", title.line, "the title must come before any other content")

        def normal(value: str) -> str:
            return re.sub(r"[^a-z0-9]", "", value.lower())

        name = self.manifest.get("name")
        names = [name, name.split("/")[-1]] if isinstance(name, str) else []
        names.append(self.project.name)
        shown = normal(plain(title.text))
        aliased = re.search(r"_\([^)]+\)_|\*\([^)]+\)\*", title.text)
        if not aliased and not any(normal(n) and normal(n) in shown for n in names):
            self.add(
                "title-name", "warning", title.line,
                f"title does not name the project ({', '.join(dict.fromkeys(names))}); "
                "add it as _(name)_",
            )
        return title

    def check_description(self, title: Heading, sections: list[Heading]) -> None:
        limit = min(
            [h.line for h in self.doc.headings if h.line >= title.end] or [len(self.doc.lines)]
        )
        paragraph: list[int] = []
        for i in range(title.end, limit):
            line = self.doc.prose[i]
            skipped = (
                not line.strip()
                or BADGE_LINE_RE.match(line)
                or HTML_ONLY_LINE_RE.match(line)
                or REF_DEF_RE.match(line)
            )
            if i in self.doc.code or (skipped and paragraph):
                break
            if not skipped:
                paragraph.append(i)
        if not paragraph:
            self.add("description", "error", title.line, "no short description under the title")
            return
        first = paragraph[0]
        raw = self.doc.lines[first].strip()
        if raw.startswith(">"):
            self.add("description", "error", first, "the short description must not be a quote")
            return
        if len(paragraph) > 1:
            self.add(
                "description", "error", first,
                "the short description must be one line followed by a blank line",
            )
            return
        text = plain(raw)
        if len(text) >= DESCRIPTION_LIMIT:
            self.add(
                "description", "error", first,
                f"short description is {len(text)} characters, the limit is under {DESCRIPTION_LIMIT}",
            )
        expected = self.manifest.get("description")
        if isinstance(expected, str) and expected.strip() and expected.strip() != text:
            self.add(
                "description-manifest", "error", first,
                f"short description differs from package.json: {expected.strip()!r}",
            )

    def check_sections(self, sections: list[Heading]) -> None:
        names: list[str] = []
        for heading in sections:
            shown = plain(heading.text).lower()
            if shown in ALIASES:
                wanted = ALIASES[shown]
                self.add(
                    "section-title", "error", heading.line,
                    f"section {plain(heading.text)!r} must be titled {wanted.capitalize()!r}",
                )
                shown = wanted
            names.append(shown)

        ranks: list[int] = []
        highest = 0
        for name in names:
            rank = RANKS.get(name, EXTRA_RANK)
            # Security is either highlighted early or one of the extra sections.
            if name == "security" and highest > rank:
                rank = EXTRA_RANK
            highest = max(highest, rank)
            ranks.append(rank)
        for i, heading in enumerate(sections):
            later = [j for j in range(i + 1, len(sections)) if ranks[j] < ranks[i]]
            if later:
                last = max(later, key=lambda j: ranks[j])
                self.add(
                    "section-order", "error", heading.line,
                    f"{plain(heading.text)!r} must come after {plain(sections[last].text)!r}",
                )

        required = ["contributing", "license"]
        if not self.docs_only:
            required = ["install", "usage", *required]
        for name in required:
            if name not in names:
                self.add("section-missing", "error", None, f"missing section {name.capitalize()!r}")

        for heading, name in zip(sections, names):
            if name in ("install", "usage") and not self.docs_only:
                body = self._body(heading)
                if not any(i in self.doc.code for i in body):
                    self.add(
                        "section-code", "error", heading.line,
                        f"{name.capitalize()!r} has no code block",
                    )

    def _body(self, heading: Heading) -> range:
        after = [h.line for h in self.doc.headings if h.line >= heading.end and h.level <= heading.level]
        return range(heading.end, after[0] if after else len(self.doc.lines))

    def check_toc(self, sections: list[Heading]) -> None:
        index = next(
            (i for i, h in enumerate(sections) if plain(h.text).lower() == "table of contents"), None
        )
        if index is None:
            if len(self.doc.lines) >= TOC_MIN_LINES:
                self.add(
                    "toc", "error", None,
                    f"{len(self.doc.lines)} lines: a 'Table of Contents' section is required",
                )
            return
        toc = sections[index]
        linked: set[str] = set()
        for i in self._body(toc):
            for match in INLINE_LINK_RE.finditer(self.doc.prose[i]):
                target = match[1].strip("<>")
                if target.startswith("#"):
                    linked.add(unquote(target[1:]).lower())
        seen: dict[str, int] = {}
        for heading in self.doc.headings:
            base = slug(heading.text)
            count = seen.get(base, 0)
            seen[base] = count + 1
            anchor = base if count == 0 else f"{base}-{count}"
            if heading.level == 2 and heading.line > toc.line and anchor not in linked:
                self.add(
                    "toc", "error", toc.line,
                    f"table of contents does not link to {plain(heading.text)!r}",
                )

    def check_license(self, sections: list[Heading]) -> None:
        heading = next(
            (h for h in sections if ALIASES.get(plain(h.text).lower(), plain(h.text).lower()) == "license"),
            None,
        )
        if heading is None:
            return
        text = " ".join(self.doc.lines[i] for i in self._body(heading)).strip()
        if not text:
            self.add("license", "error", heading.line, "the License section is empty")
            return
        declared = self.manifest.get("license")
        if not isinstance(declared, str) or declared.upper().startswith("SEE LICENSE IN"):
            return

        def normal(value: str) -> str:
            return re.sub(r"[\s\-]", "", value.lower())

        parts = [p for p in re.split(r"[()\s]+", declared) if p and p.upper() not in ("OR", "AND", "WITH")]
        missing = [p for p in parts if normal(p) not in normal(text)]
        if missing:
            self.add(
                "license", "error", heading.line,
                f"package.json declares {declared!r}, which the License section does not state",
            )

    def check_links(self) -> None:
        own = anchors(self.doc)
        others: dict[Path, set[str]] = {}
        for line, target in links(self.doc):
            if not target or SCHEME_RE.match(target):
                continue
            path_part, _, fragment = target.partition("#")
            path_part = unquote(path_part.split("?")[0])
            fragment = unquote(fragment)
            if not path_part:
                if fragment and fragment.lower() not in own and fragment not in own:
                    self.add("broken-anchor", "error", line, f"no heading for anchor #{fragment}")
                continue
            base = self.root if path_part.startswith("/") else self.readme.parent
            path = Path(os.path.normpath(base / path_part.lstrip("/")))
            if not _exists_exact(path):
                self.add("broken-link", "error", line, f"{target} does not exist")
            elif fragment and path.is_file() and path.suffix.lower() == ".md":
                if path not in others:
                    others[path] = anchors(parse(path.read_text(encoding="utf-8-sig", errors="replace")))
                if fragment.lower() not in others[path] and fragment not in others[path]:
                    self.add("broken-anchor", "error", line, f"{path_part} has no anchor #{fragment}")

        defined = {
            m[1].lower() for m in (REF_DEF_RE.match(line) for line in self.doc.prose) if m
        }
        for i, line in enumerate(self.doc.prose):
            for match in REF_USE_RE.finditer(INLINE_CODE_RE.sub("`code`", line)):
                label = (match[2] or match[1]).lower()
                if label not in defined:
                    self.add("broken-link", "error", i, f"undefined link reference [{label}]")

    def check_placeholders(self) -> None:
        for i, line in enumerate(self.doc.prose):
            match = PLACEHOLDER_RE.search(INLINE_CODE_RE.sub("", line))
            if match:
                self.add("placeholder", "warning", i, f"placeholder left in the text: {match[0]}")

    def check_commands(self) -> None:
        if not self.manifest:
            return
        scripts = self.manifest.get("scripts")
        scripts = scripts if isinstance(scripts, dict) else {}
        for i, line in enumerate(self.doc.lines):
            for match in RUN_RE.finditer(line):
                name = match[1].rstrip(".:")
                if name not in scripts:
                    self.add(
                        "unknown-script", "warning", i,
                        f"{match[0].rstrip('.:')!r}: package.json has no script {name!r}",
                    )


def _exists_exact(path: Path) -> bool:
    """Existence with the exact letter case, as a case-sensitive server sees it."""
    if not path.exists():
        return False
    while path.parent != path:
        try:
            if path.name not in os.listdir(path.parent):
                return False
        except PermissionError:
            return True
        path = path.parent
    return True


def check(project: Path, readme: Path | None = None, docs_only: bool = False) -> tuple[Path | None, list[Finding]]:
    project = project.resolve()
    if readme is None:
        candidates = sorted(
            p for p in project.iterdir()
            if p.is_file() and re.fullmatch(r"readme(\.(md|markdown|org|rst|html|txt))?", p.name, re.I)
        )
        if not candidates:
            return None, [Finding("missing", "error", None, "no README in the project directory")]
        readme = next((p for p in candidates if p.name == "README.md"), candidates[0])
        if readme.suffix.lower() not in (".md", ".markdown"):
            return readme, [Finding(
                "format", "warning", None,
                f"{readme.name}: only Markdown is checked, review this file by hand",
            )]
    findings = Checker(project, readme.resolve(), docs_only).run()
    if re.fullmatch(r"readme\..*", readme.name, re.I) and not readme.name.startswith("README."):
        findings.insert(0, Finding("filename", "error", None, f"{readme.name} must be named README.md"))
    return readme, findings


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Check a project's README.")
    parser.add_argument("--project", type=Path, default=Path("."), help="project or package directory")
    parser.add_argument("--readme", type=Path, help="README to check (default: the one in --project)")
    parser.add_argument(
        "--docs-only", action="store_true",
        help="documentation repository: Install and Usage are optional",
    )
    parser.add_argument("--json", action="store_true", help="machine-readable output")
    args = parser.parse_args(argv)

    if not args.project.is_dir():
        print(f"not a directory: {args.project}", file=sys.stderr)
        return 2
    if args.readme and not args.readme.is_file():
        print(f"not a file: {args.readme}", file=sys.stderr)
        return 2

    readme, findings = check(args.project, args.readme, args.docs_only)
    errors = sum(f.severity == "error" for f in findings)
    warnings = len(findings) - errors

    if args.json:
        print(json.dumps({
            "readme": str(readme) if readme else None,
            "errors": errors,
            "warnings": warnings,
            "findings": [asdict(f) for f in findings],
        }, indent=2))
    else:
        name = readme.name if readme else "README"
        for f in findings:
            where = f"{name}:{f.line}" if f.line else name
            print(f"{f.severity:7} {where} [{f.rule}] {f.message}")
        print(f"{errors} error(s), {warnings} warning(s)")
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
