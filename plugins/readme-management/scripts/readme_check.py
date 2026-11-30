#!/usr/bin/env python3
"""README checker: the rules of ``../CONVENTIONS.md`` that a machine decides.

``python3 readme_check.py [PATH] [--json]`` checks one README: PATH is a README
file or a folder, by default the root of the current repository.

Standard library only. Deterministic. Reads files, never writes, never uses the
network.

Exit code: 0 checked with no error, 1 checked with errors, 2 not checked.
"""

from __future__ import annotations

import sys

# Before anything an older interpreter cannot run.
if sys.version_info < (3, 11):
    sys.stderr.write("readme_check.py needs Python 3.11 or later.\n")
    sys.exit(2)

import argparse
import html
import json
import os
import re
import tomllib
import unicodedata
from bisect import bisect_right
from dataclasses import asdict, dataclass
from pathlib import Path
from urllib.parse import unquote

RULES = {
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

DESCRIPTION_LIMIT = 120
TOC_FROM_LINES = 100

# Rank of each standard level-two section; a README lists them in increasing rank.
RANKS = {
    "table of contents": 1,
    "background": 3,
    "install": 4,
    "usage": 5,
    "api": 7,
    "maintainers": 8,
    "maintainer": 8,
    "thanks": 9,
    "credits": 9,
    "acknowledgements": 9,
    "contributing": 10,
    "license": 11,
}
FREE_RANK = 6  # any other section sits between Usage and API
SECURITY_RANKS = (2, FREE_RANK)  # its own slot, or among the free sections
NEAR_MISSES = {"installation": "install", "licence": "license", "contribute": "contributing"}
REQUIRED = ("install", "usage", "contributing", "license")
CODE_SECTIONS = ("install", "usage")  # not required in a documentation-only repository

SPDX_IDENTIFIERS = (
    "0BSD", "AFL-3.0", "AGPL-3.0", "Apache-1.1", "Apache-2.0", "Artistic-2.0",
    "BlueOak-1.0.0", "BSD-2-Clause", "BSD-3-Clause", "BSD-4-Clause", "BSL-1.0",
    "BUSL-1.1", "CC-BY-4.0", "CC-BY-SA-4.0", "CC0-1.0", "CDDL-1.0", "ECL-2.0",
    "Elastic-2.0", "EPL-1.0", "EPL-2.0", "EUPL-1.2", "GPL-2.0", "GPL-3.0", "ISC",
    "LGPL-2.1", "LGPL-3.0", "MIT", "MIT-0", "MPL-2.0", "MS-PL", "MS-RL", "NCSA",
    "OFL-1.1", "OSL-3.0", "PostgreSQL", "SSPL-1.0", "Unlicense", "UPL-1.0",
    "WTFPL", "Zlib",
)
SPDX_SHAPE = r"[A-Za-z][A-Za-z0-9]*(?:-[A-Za-z]+)*-\d+\.\d+(?:\.\d+)?(?:-only|-or-later)?"
LICENSE_NAMES = (
    "MIT License", "ISC License", "Apache License", "BSD License", "BSD 2-Clause",
    "BSD 3-Clause", "GNU General Public License", "GNU Lesser General Public License",
    "GNU Affero General Public License", "Mozilla Public License",
    "Eclipse Public License", "Boost Software License", "Artistic License",
    "European Union Public Licence", "European Union Public License",
    "SIL Open Font License", "zlib License", "The Unlicense", "Creative Commons Zero",
    "Creative Commons Attribution",
)

MANIFESTS = (
    ("package.json", json.loads, ((),)),
    ("pyproject.toml", tomllib.loads, (("project",), ("tool", "poetry"))),
    ("Cargo.toml", tomllib.loads, (("package",),)),
)

SKIPPED = {".git", ".github", "node_modules"}
DOCUMENTATION_SUFFIXES = {
    ".md", ".markdown", ".mdx", ".txt", ".rst", ".adoc", ".pdf",
    ".png", ".jpg", ".jpeg", ".gif", ".svg", ".webp", ".avif", ".bmp", ".ico",
    ".tif", ".tiff", ".heic",
    ".ttf", ".otf", ".woff", ".woff2", ".eot",
}
META_FILES = {
    "LICENSE", "NOTICE", "AUTHORS", "CODEOWNERS", "CNAME", ".gitignore",
    ".gitattributes", ".editorconfig", ".DS_Store",
}

QUOTE_RE = re.compile(r"^(?: {0,3}>[ \t]?)+")
LIST_RE = re.compile(r"^ *(?:[-*+]|\d{1,9}[.)])(?: {1,4}(?! )|[ \t]|$)")
FENCE_RE = re.compile(r"^(`{3,}|~{3,})(.*)$")
ATX_RE = re.compile(r"^(#{1,6})(?=[ \t]|$)(.*)$")
SETEXT_RE = re.compile(r"^(?:=+|-+)[ \t]*$")
BREAK_RE = re.compile(r"^([-*_])(?:[ \t]*\1){2,}[ \t]*$")
TABLE_RE = re.compile(r"^(?=.*\|)\|?[ \t]*:?-+:?[ \t]*(?:\|[ \t]*:?-+:?[ \t]*)*\|?[ \t]*$")
DEFINITION_RE = re.compile(
    r"^\[((?!\^)(?:\\.|[^\\\[\]])+)\]:[ \t]*(<[^<>]*>|\S+)"
    r"(?:[ \t]+(?:\"[^\"]*\"|'[^']*'|\([^()]*\)))?[ \t]*$"
)
DEFINITION_TITLE_RE = re.compile(r"^(?:\"[^\"]*\"|'[^']*'|\([^()]*\))[ \t]*$")
# What ends a paragraph, hence a code span, without a blank line.
INTERRUPT_RE = re.compile(r"^ {0,3}(?:```|~~~|#{1,6}[ \t]|<!--|(?:[-*+]|\d{1,9}[.)])[ \t])")
MARKER_RE = re.compile(r"<!--\s*PROJECT:.*?-->")
RAW_BLOCK_RE = re.compile(r"^<(pre|script|style|textarea)(?=[ \t>]|$)", re.I)
BLOCK_TAG_RE = re.compile(
    r"^</?(?:address|article|aside|base|basefont|blockquote|body|caption|center|col"
    r"|colgroup|dd|details|dialog|dir|div|dl|dt|fieldset|figcaption|figure|footer|form"
    r"|frame|frameset|h[1-6]|head|header|hr|html|iframe|legend|li|link|main|menu"
    r"|menuitem|nav|noframes|ol|optgroup|option|p|param|search|section|summary|table"
    r"|tbody|td|tfoot|th|thead|title|tr|track|ul)(?=[ \t/>]|$)",
    re.I,
)
_ATTRIBUTE = r"""\s+([^\s"'=<>`/\x00]+)(?:\s*=\s*(?:"([^"]*)"|'([^']*)'|([^\s"'=<>`]+)))?"""
ATTRIBUTE_RE = re.compile(_ATTRIBUTE)
TAG_RE = re.compile(
    rf"<(?:[A-Za-z][A-Za-z0-9-]*(?:{_ATTRIBUTE})*\s*/?|/[A-Za-z][A-Za-z0-9-]*\s*)>"
)
HTML_HEADING_RE = re.compile(r"<h([1-6])(?=[\s>])[^>]*>(.*?)</h\1\s*>", re.I | re.S)
HTML_CODE_RE = re.compile(
    r"(<(code|pre)(?=[\s>])[^>]*>)((?:(?!\n[ \t]*\n).)*?)(?=</\2\s*>)", re.I | re.S
)
CODE_SPAN_RE = re.compile(r"(?<![`\\])(`+)(?!`)(.+?)(?<!`)\1(?!`)", re.S)
AUTOLINK_RE = re.compile(r"<((?:[A-Za-z][A-Za-z0-9+.\-]+:|[\w.+\-]+@)[^\s<>]*)>")
EMPHASIS_RES = (
    re.compile(r"(?<![\w\\])(_{1,3})(?=[^\s_])(.+?)(?<=[^\s_\\])\1(?!\w)", re.S),
    re.compile(r"(?<!\\)(\*{1,3})(?=[^\s*])(.+?)(?<=[^\s*\\])\1", re.S),
    re.compile(r"(?<!\\)(~~)(?=\S)(.+?)(?<=\S)\1", re.S),
)
ESCAPE_RE = re.compile(r"\\([!-/:-@\[-`{-~])")
EXTERNAL_RE = re.compile(r"^(?:[A-Za-z][A-Za-z0-9+.\-]+:|//)")


@dataclass
class Finding:
    rule: str
    severity: str  # "error" | "warning"
    line: int | None
    message: str
    fix: str


@dataclass
class Heading:
    level: int
    source: str  # Markdown or HTML of the text
    start: int  # index of the first line of the heading
    end: int  # index of the first line after it
    offset: int  # position of the heading in the document
    nested: bool = False  # inside a quote or a list: an anchor, not a section


@dataclass
class Link:
    offset: int  # position of the opening bracket or tag
    target: str | None  # None: a reference that is not defined
    label: str
    image: bool


@dataclass
class Document:
    """A Markdown file. `text` and `bare` have one entry per line of the source."""

    text: list[str]  # lines without comments
    bare: list[str]  # lines reduced to their words: no comment, image, tag or link syntax
    bare_source: str  # the same, joined, with every position kept
    kinds: list[str]
    starts: list[int]
    headings: list[Heading]
    links: list[Link]
    markers: list[int]  # lines of the PROJECT markers
    definitions: dict[str, str]
    anchors: list[str]  # one per heading
    ids: set[str]  # anchors written in HTML

    def line_of(self, offset: int) -> int:
        return bisect_right(self.starts, offset) - 1


# --------------------------------------------------------------------------- #
# Markdown reading
# --------------------------------------------------------------------------- #

def label_key(label: str) -> str:
    return " ".join(label.split()).casefold()


def _closing_bracket(text: str, opening: int) -> int:
    depth = 0
    i = opening
    while i < len(text):
        if text[i] == "\\":
            i += 2
            continue
        if text[i] == "[":
            depth += 1
        elif text[i] == "]":
            depth -= 1
            if depth == 0:
                return i
        i += 1
    return -1


def _destination(text: str, opening: int) -> tuple[int, int, int] | None:
    """Parse `(destination "title")`: its start, its end, and the position after `)`."""
    def blank(position: int) -> int:
        while position < len(text) and text[position].isspace():
            position += 1
        return position

    i = blank(opening + 1)
    if text.startswith("<", i):
        close = text.find(">", i + 1)
        if close < 0 or "\n" in text[i:close]:
            return None
        start, end, i = i + 1, close, close + 1
    else:
        start, depth = i, 0
        while i < len(text) and not text[i].isspace():
            if text[i] == "\\":
                i += 2
                continue
            if text[i] == "(":
                depth += 1
            elif text[i] == ")":
                if depth == 0:
                    break
                depth -= 1
            i += 1
        if depth:
            return None
        end = i
    after = blank(i)
    if after > i and after < len(text) and text[after] in "\"'(":
        closer = ")" if text[after] == "(" else text[after]
        close = after + 1
        while close < len(text) and text[close] != closer:
            close += 2 if text[close] == "\\" else 1
        if close >= len(text):
            return None
        after = blank(close + 1)
    if not text.startswith(")", after):
        return None
    return start, end, after + 1


def scan_links(markup: str, source: str, definitions: dict[str, str]):
    """Yield (Link, spans to remove to read the text) for the Markdown links of a block.

    `markup` has code blanked out and gives the structure; `source`, of the same
    length, gives the destinations.
    """
    skipped: set[int] = set()  # brackets in destinations and labels already read

    def skip(start: int, end: int) -> None:
        skipped.update(i for i in range(start, end) if markup[i] == "[")

    for match in re.finditer(r"\\.|\[", markup, re.S):
        opening = match.start()
        if match[0] != "[" or opening in skipped:
            continue
        closing = _closing_bracket(markup, opening)
        if closing < 0:
            continue
        image = markup[max(opening - 1, 0):opening] == "!" and markup[max(opening - 2, 0)] != "\\"
        start = opening - 1 if image else opening
        label = source[opening + 1:closing]
        after = closing + 1
        target, end = None, None
        if markup.startswith("(", after):
            parsed = _destination(markup, after)
            if parsed:
                target, end = source[parsed[0]:parsed[1]], parsed[2]
        elif markup.startswith("[", after):
            close = markup.find("]", after + 1)
            if close >= 0 and "[" not in markup[after + 1:close]:
                label = source[after + 1:close] or label
                target, end = definitions.get(label_key(label)), close + 1
                if target is None:
                    skip(after, end)
                    glued = start > 0 and markup[start - 1].isalnum()  # `matrix[0][1]`
                    if label.strip() and not label.startswith("^") and not glued:
                        yield Link(start, None, label, image), []
                    continue
        if end is None:
            target = definitions.get(label_key(label))
            if target is None:
                continue
            end = after
        skip(after, end)
        spans = [(start, end)] if image else [(opening, opening + 1), (closing, end)]
        yield Link(start, target, label, image), spans


def _remove(text: str, spans: list[tuple[int, int]], keep_positions: bool = False) -> str:
    chars = list(text)
    for start, end in spans:
        for i in range(start, min(end, len(chars))):
            if chars[i] != "\n":
                chars[i] = " " if keep_positions else ""
    return "".join(chars)


def visible(source: str, definitions: dict[str, str] | None = None, collapse: bool = True) -> str:
    """The text a reader sees for a piece of Markdown."""
    codes: list[str] = []

    def keep(match: re.Match) -> str:
        code = match[2].replace("\n", " ")
        if code.startswith(" ") and code.endswith(" ") and code.strip():
            code = code[1:-1]
        codes.append(code)
        return f"\x01{len(codes) - 1}\x01"

    text = CODE_SPAN_RE.sub(keep, source.replace("\x01", ""))
    spans = [s for _, found in scan_links(text, text, definitions or {}) for s in found]
    text = _remove(text, spans)
    text = AUTOLINK_RE.sub(r"\1", text)
    text = re.sub(r"<br\s*/?>", " ", text, flags=re.I)
    text = TAG_RE.sub("", text)
    for pattern in EMPHASIS_RES:
        previous = None
        while previous != text:
            previous, text = text, pattern.sub(r"\2", text)
    text = re.sub(r"\\(?=\n)", "", text)
    text = html.unescape(ESCAPE_RE.sub(r"\1", text))
    text = re.sub("\x01(\\d+)\x01", lambda m: codes[int(m[1])], text)
    return " ".join(text.split()) if collapse else text.replace("\n", " ")


def slug(text: str) -> str:
    """The anchor GitHub gives to a heading showing `text`."""
    kept = (
        c for c in text.lower()
        if c in "- " or unicodedata.category(c)[0] in "LNM" or unicodedata.category(c) == "Pc"
    )
    return "".join(kept).replace(" ", "-")


def _blocks(lines: list[str]):
    """Read the block structure: line kinds, comments, code and Markdown headings."""
    source = "\n".join(lines)
    starts = [0]
    for line in lines[:-1]:
        starts.append(starts[-1] + len(line) + 1)
    text = list(source)  # comments blanked
    markup = list(source)  # comments and code blanked
    kinds = ["blank"] * len(lines)
    headings: list[Heading] = []
    markers: list[int] = []
    definitions: dict[str, str] = {}

    def blank(buffer: list[str], start: int, end: int, filler: str = " ") -> None:
        for position in range(start, end):
            if buffer[position] != "\n":
                buffer[position] = filler

    def code_line(index: int) -> None:
        kinds[index] = "code"
        blank(markup, starts[index], starts[index] + len(lines[index]))

    def paragraph_end(index: int) -> int:
        last = index
        if not lines[index].lstrip().startswith(("#", "|")):
            while last + 1 < len(lines):
                following = QUOTE_RE.sub("", lines[last + 1])
                if not following.strip() or INTERRUPT_RE.match(following):
                    break
                last += 1
        return starts[last] + len(lines[last])

    def inline(index: int, position: int, content: int, markdown: bool):
        """Find comments and code spans from `position` of a line.

        Returns whether a comment opens the block, and what runs past the line.
        """
        line, start = lines[index], starts[index]
        opens_block = False
        pattern = re.compile(r"\\.|`+|<!--" if markdown else r"<!--")
        while found := pattern.search(line, position):
            position = found.end()
            begin = start + found.start()
            if found[0].startswith("`"):
                width = len(found[0])
                closer = re.compile(rf"(?<!`)`{{{width}}}(?!`)").search(
                    source, start + position, paragraph_end(index)
                )
                if not closer:
                    continue
                end, kind = closer.end(), "paragraph"
                blank(markup, begin, end, "\x00")
            elif found[0] == "<!--":
                at_start = found.start() >= content and not line[content:found.start()].strip()
                limit = len(source) if at_start or not markdown else paragraph_end(index)
                closer = source.find("-->", begin + 2, limit)
                if closer < 0 and not (at_start and markdown):
                    continue
                end = len(source) if closer < 0 else closer + 3
                if closer >= 0 and re.match(r"<!--\s*PROJECT:", source[begin:end]):
                    markers.append(index)
                blank(text, begin, end)
                blank(markup, begin, end)
                kind = "comment" if at_start or not markdown else "paragraph"
                if at_start:
                    opens_block, markdown = True, False
                    pattern = re.compile(r"<!--")
            else:
                continue  # escaped character
            if end > start + len(line):
                return opens_block, (end, kind)
            position = end - start
        return opens_block, None

    fence = None  # (character, length, quote depth, indentation)
    raw_end = None  # closing tag of an open <pre>-like block
    html_block = False
    lists: list[int] = []  # content column of each open list item
    paragraph: list[int] = []  # lines a setext underline would turn into a heading
    previous = "blank"
    running = None  # (end, kind) of a comment or code span crossing lines
    destination_line = None  # second line of a definition written on two lines
    first = 0

    if len(lines) > 2 and lines[0].rstrip() == "---" and lines[1].strip():
        for i in range(1, len(lines)):
            if lines[i].rstrip() in ("---", "..."):
                first = i + 1
                for j in range(first):
                    code_line(j)
                    kinds[j] = "frontmatter"
                    markers.extend(j for _ in MARKER_RE.finditer(lines[j]))
                break

    for i in range(first, len(lines)):
        line, start = lines[i], starts[i]
        if running:
            end, kind = running
            if end <= start + len(line):
                running = None
                was_block = kind == "comment"
                kind = "html" if was_block else "paragraph"
                _, running = inline(i, max(end - start, 0), len(line), not was_block)
            kinds[i] = previous = kind
            if kind == "paragraph":
                paragraph.append(i)
            continue

        quote = QUOTE_RE.match(line)
        depth = quote[0].count(">") if quote else 0
        remainder = line[quote.end():] if quote else line

        if fence:
            character, length, fence_depth, indent = fence
            inner = line
            for _ in range(fence_depth):
                inner = re.sub(r"^ {0,3}>[ \t]?", "", inner)
            inner = inner.expandtabs(4)
            width = len(inner) - len(inner.lstrip())
            if depth < fence_depth or (indent and inner.strip() and width < indent):
                fence = None  # the quote or list item holding the block ended
            else:
                closing = rf" *{re.escape(character)}{{{length},}}[ \t]*"
                if re.fullmatch(closing, inner) and width - indent <= 3:
                    fence = None
                code_line(i)
                previous, paragraph = "code", []
                continue
        if raw_end:
            code_line(i)
            if raw_end in line.lower():
                raw_end = None
            previous = "code"
            continue
        if not remainder.strip():
            html_block, previous, paragraph = False, "blank", []
            continue
        if html_block:
            kinds[i] = previous = "html"
            _, running = inline(i, 0, len(line), False)
            continue

        body = remainder.expandtabs(4)
        indentation = len(body) - len(body.lstrip())
        content = body.lstrip()
        item = LIST_RE.match(body)
        if item and (
            BREAK_RE.match(content)
            # In a paragraph, only a bullet or a list starting at 1 opens a list.
            or previous == "paragraph" and content[0].isdigit()
            and not re.match(r"1[.)]", content)
        ):
            item = None
        open_text = previous in ("paragraph", "list", "quote", "table")
        if lists and indentation < lists[-1]:
            lazy = previous == "list" and not item and not INTERRUPT_RE.match(content)
            if not lazy:
                while lists and indentation < lists[-1]:
                    lists.pop()
        base = lists[-1] if lists else 0

        if indentation - base >= 4 and not open_text:
            code_line(i)
            previous, paragraph = "code", []
            continue

        content_start = len(line) - len(remainder.lstrip())
        kind = None
        if indentation - base <= 3:
            if item:
                base = len(item[0]) if body[item.end():].strip() else len(item[0].rstrip()) + 1
                lists.append(base)
                content = body[item.end():].lstrip()
                found = LIST_RE.match(remainder)
                if found:
                    content_start = len(line) - len(remainder[found.end():].lstrip())
                kind = "list"
            opening = FENCE_RE.match(content)
            raw = RAW_BLOCK_RE.match(content)
            definition = DEFINITION_RE.match(content)
            if not definition and content.rstrip().endswith("]:") and i + 1 < len(lines):
                definition = DEFINITION_RE.match(f"{content.rstrip()} {lines[i + 1].strip()}")
                two_lines = bool(definition)
            else:
                two_lines = False
            if opening and not (opening[1][0] == "`" and "`" in opening[2]):
                fence = (opening[1][0], len(opening[1]), depth, base)
                code_line(i)
                previous, paragraph = "code", []
                continue
            if raw:
                closing = f"</{raw[1].lower()}"
                raw_end = None if closing in content.lower() else closing
                code_line(i)
                previous, paragraph = "code", []
                continue
            if ATX_RE.match(content):
                kind = "heading"
            elif SETEXT_RE.match(content) and paragraph and not depth and not lists:
                kind = "underline"
            elif BREAK_RE.match(content):
                kind = "hr"
            elif TABLE_RE.match(content) and previous in ("paragraph", "list", "quote"):
                kind = "table"
                kinds[i - 1] = "table"
            elif definition and (not open_text or item):
                kind = "definition"
                definitions.setdefault(label_key(definition[1]), definition[2].strip("<>"))
                destination_line = i + 1 if two_lines else None
            elif i == destination_line or (
                previous == "definition" and DEFINITION_TITLE_RE.match(content)
            ):
                kind = "definition"
            elif BLOCK_TAG_RE.match(content) or (
                not open_text and TAG_RE.fullmatch(content.rstrip())
            ):
                kind, html_block = "html", True
        if kind is None:
            if previous == "table":
                kind = "table"
            elif depth:
                kind = "quote"
            elif lists:
                kind = "list"
            else:
                kind = previous if previous in ("quote", "list") else "paragraph"

        opens_block, running = inline(i, 0, content_start, kind != "html")
        if opens_block and kind in ("paragraph", "list", "quote"):
            kind = "html"
        current = "".join(text[start:start + len(line)])
        if kind == "heading":
            found = ATX_RE.match(current[content_start:].strip())
            if found:
                words = re.sub(r"(?:^|[ \t])#+[ \t]*$", "", found[2].rstrip()).strip()
                headings.append(Heading(
                    len(found[1]), words, i, i + 1, start, bool(depth or lists)
                ))
        if kind == "underline":
            head = paragraph[0]
            words = "\n".join(
                "".join(text[starts[j]:starts[j] + len(lines[j])]).strip() for j in paragraph
            ).strip()
            level = 1 if content.startswith("=") else 2
            headings.append(Heading(level, words, head, i + 1, starts[head]))
            for j in (*paragraph, i):
                kinds[j] = "heading"
            previous, paragraph = "heading", []
            continue
        kinds[i] = previous = kind
        paragraph = [*paragraph, i] if kind == "paragraph" else []

    return starts, "".join(text), "".join(markup), kinds, headings, markers, definitions


def parse(source: str) -> Document:
    lines = source.replace("\r\n", "\n").replace("\r", "\n").split("\n")
    if lines and not lines[-1]:
        lines.pop()
    if not lines:
        return Document([], [], "", [], [], [], [], [], {}, [], set())
    starts, text, markup, kinds, headings, markers, definitions = _blocks(lines)
    markup = HTML_CODE_RE.sub(lambda m: m[1] + re.sub(r"[^\n]", "\x00", m[3]), markup)

    # Markdown links: HTML blocks and definitions are not read as Markdown.
    markdown = markup.split("\n")
    blocks: list[tuple[int, int]] = []  # ranges of lines read together
    for i, kind in enumerate(kinds):
        if kind in ("html", "comment", "definition", "code", "frontmatter"):
            markdown[i] = " " * len(markdown[i])
        if not markdown[i].strip():
            continue
        alone = kind in ("heading", "table")
        if blocks and blocks[-1][1] == i and not alone and kinds[i - 1] not in ("heading", "table"):
            blocks[-1] = (blocks[-1][0], i + 1)
        else:
            blocks.append((i, i + 1))
    markdown_source = "\n".join(markdown)

    links: list[Link] = []
    spans: list[tuple[int, int]] = []
    destinations: set[int] = set()  # "<" written inside a link, not an HTML tag
    for first, after in blocks:
        begin, end = starts[first], starts[after - 1] + len(lines[after - 1])
        block = markdown_source[begin:end]
        for link, found in scan_links(block, text[begin:end], definitions):
            link.offset += begin
            links.append(link)
            spans.extend((a + begin, b + begin) for a, b in found)
            for a, b in found[-1:]:
                destinations.update(i for i in range(a + begin + 1, b + begin) if text[i] == "<")

    ids: set[str] = set()
    for tag in TAG_RE.finditer(markup):
        if tag.start() in destinations:
            continue  # `<...>` around a destination
        spans.append(tag.span())
        name = re.match(r"</?([A-Za-z0-9-]+)", tag[0])[1].lower()
        for found in ATTRIBUTE_RE.finditer(text[tag.start():tag.end()]):
            attribute = found[1].lower()
            written = next((v for v in found.groups()[1:] if v is not None), None)
            if written is None:
                continue
            value = html.unescape(written)
            if attribute == "id" or (attribute == "name" and name == "a"):
                ids.add(value)
            elif attribute in ("href", "src"):
                links.append(Link(tag.start(), value, value, name == "img" and attribute == "src"))

    for found in HTML_HEADING_RE.finditer(markup):
        first = bisect_right(starts, found.start()) - 1
        last = bisect_right(starts, found.end() - 1) - 1
        if kinds[first] != "heading":
            inner = " ".join(text[found.start(2):found.end(2)].split())
            headings.append(Heading(
                int(found[1]), inner, first, last + 1, found.start(),
                kinds[first] in ("quote", "list"),
            ))
    headings.sort(key=lambda h: h.offset)

    anchors: list[str] = []
    seen: dict[str, int] = {}
    for heading in headings:
        base = anchor = slug(visible(heading.source, definitions, collapse=False))
        while anchor in seen:
            seen[base] += 1
            anchor = f"{base}-{seen[base]}"
        seen[anchor] = 0
        anchors.append(anchor)

    bare = _remove(text, spans, keep_positions=True)
    return Document(
        text.split("\n"), bare.split("\n"), bare, kinds, starts, headings, links,
        sorted(markers), definitions, anchors, ids,
    )


def read(path: Path) -> Document:
    return parse(path.read_text(encoding="utf-8-sig", errors="replace"))


# --------------------------------------------------------------------------- #
# The project around the README
# --------------------------------------------------------------------------- #

def repository_root(folder: Path) -> Path | None:
    return next((p for p in (folder, *folder.parents) if (p / ".git").exists()), None)


def origin_name(root: Path) -> str | None:
    """Last segment of the `origin` URL, from a clone or a worktree."""
    try:
        git = root / ".git"
        if git.is_file():
            pointer = re.match(r"gitdir:\s*(.+)", git.read_text(encoding="utf-8").strip())
            if not pointer:
                return None
            git = root / pointer[1]
            if (git / "commondir").is_file():
                git = git / (git / "commondir").read_text(encoding="utf-8").strip()
        config = (git / "config").read_text(encoding="utf-8", errors="replace")
    except (OSError, UnicodeError):
        return None
    in_origin = False
    for line in config.splitlines():
        line = line.strip()
        if line.startswith("["):
            in_origin = bool(re.match(r'\[\s*(?i:remote)\s+"origin"\s*\]', line))
        elif in_origin and (found := re.match(r"(?i:url)\s*=\s*(\"[^\"]*\"|[^#;]*)", line)):
            url = found[1].strip().strip('"').rstrip("/").removesuffix(".git").rstrip("/")
            return re.split(r"[/:]", url)[-1] or None
    return None


def documentation_only(root: Path) -> bool:
    for _, folders, files in os.walk(root):
        folders[:] = [f for f in folders if f not in SKIPPED]
        for name in files:
            if name in SKIPPED or name in META_FILES:
                continue
            if os.path.splitext(name)[1].lower() not in DOCUMENTATION_SUFFIXES:
                return False
    return True


def read_manifest(folder: Path) -> tuple[dict[str, str], list[str]]:
    """Name, description and license declared as text, and the manifests ignored."""
    values: dict[str, str] = {}
    notes: list[str] = []
    for name, load, tables in MANIFESTS:
        path = folder / name
        if not path.is_file():
            continue
        try:
            data = load(path.read_text(encoding="utf-8-sig"))
            if not isinstance(data, dict):
                raise ValueError("not an object")
        except (OSError, ValueError, RecursionError) as error:
            notes.append(f"{name} ignored, it cannot be parsed: {' '.join(str(error).split())}")
            continue
        for keys in tables:
            table = data
            for key in keys:
                table = table.get(key) if isinstance(table, dict) else None
            if not isinstance(table, dict):
                continue
            for field in ("name", "description", "license"):
                value = table.get(field)
                if isinstance(value, str) and value.strip():
                    values.setdefault(field, value.strip())
    return values, notes


def exact_path(base: Path, relative: str) -> Path | None:
    """The file `relative` names from `base`, with the exact letter case."""
    if "\x00" in relative:
        return None
    current = base
    for part in relative.split("/"):
        if part in ("", "."):
            continue
        if part == "..":
            current = current.parent
            continue
        try:
            if part not in os.listdir(current):
                return None
        except PermissionError:
            pass  # the folder cannot be listed: trust the name
        except OSError:
            return None
        current = current / part
    if not os.path.exists(current) or (relative.endswith("/") and not os.path.isdir(current)):
        return None
    return current


# --------------------------------------------------------------------------- #
# Rules
# --------------------------------------------------------------------------- #

def normal(value: str) -> str:
    """Lower-cased, letters and digits only."""
    return "".join(c for c in value.lower() if c.isalnum())


def mentions(text: str, name: str) -> bool:
    """Whether consecutive whole words of `text` spell the normalized `name`."""
    words = re.findall(r"[^\W_]+", text.lower())
    for i in range(len(words)):
        joined = ""
        for word in words[i:]:
            joined += normal(word)
            if len(joined) >= len(name):
                break
        if joined == name:
            return True
    return False


class Checker:
    def __init__(self, readme: Path):
        self.readme = readme
        self.doc = read(readme)
        # as written: `doc.text` has the comments blanked
        self.written = readme.read_text(encoding="utf-8-sig", errors="replace").split("\n")
        folder = readme.parent
        found = repository_root(folder)
        self.root = found or folder
        self.in_repository = found is not None
        self.docs_only = documentation_only(self.root)
        self.manifest, self.notes = read_manifest(folder)
        origin = origin_name(found) if found == folder else None
        self.repository = origin or folder.name
        self.findings: list[Finding] = []

        doc = self.doc
        self.images: dict[int, list[Link]] = {}
        for link in doc.links:
            if link.image:
                self.images.setdefault(doc.line_of(link.offset), []).append(link)
        top = [h for h in doc.headings if not h.nested]
        self.title = next((h for h in top if h.level == 1), None)
        self.sections = [h for h in top if h.level == 2]
        self.names = [visible(h.source, doc.definitions).lower() for h in self.sections]
        self.boundaries = [h.start for h in top if h.level <= 2]
        self.first_section = self.sections[0].start if self.sections else len(doc.text)
        self.description = self._description_lines()
        self.held: set[int] = set()
        if self.title and self._holds_marker(self.title.start, self.title.end):
            self.held.update(range(self.title.start, self.title.end))
        if self._holds_marker(self.description.start, self.description.stop):
            self.held.update(self.description)
        for section in self.sections:
            body = self._section_lines(section)
            if self._holds_marker(body.start, body.stop):
                self.held.update(body)

    def add(self, rule: str, line: int | None, message: str, fix: str) -> None:
        number = None if line is None else line + 1
        self.findings.append(Finding(rule, RULES[rule], number, message, fix))

    def run(self) -> list[Finding]:
        self.check_missing_sections()
        self.check_order()
        self.check_license()
        self.check_toc()
        self.check_description()
        self.check_links()
        self.check_placeholders()
        self.check_title_name()
        return sorted(
            self.findings,
            key=lambda f: (f.severity != "error", f.line or 0, list(RULES).index(f.rule)),
        )

    def _holds_marker(self, start: int, end: int) -> bool:
        return any(start <= line < end for line in self.doc.markers)

    def _section_lines(self, section: Heading) -> range:
        end = next((b for b in self.boundaries if b >= section.end), len(self.doc.text))
        return range(section.start, end)

    def _section(self, name: str) -> Heading | None:
        return next((h for h, n in zip(self.sections, self.names) if n == name), None)

    def _badges(self, line: int) -> bool:
        return any(
            link.target and EXTERNAL_RE.match(link.target)
            and re.search(r"badge|shields\.io", link.target, re.I)
            for link in self.images.get(line, [])
        )

    def _banner(self, line: int) -> bool:
        images = self.images.get(line, [])
        return (
            len(images) == 1 and bool(images[0].target)
            and not EXTERNAL_RE.match(images[0].target) and not self.doc.bare[line].strip()
        )

    def _description_lines(self) -> range:
        """Lines of the short description, or of the marker standing for it."""
        doc = self.doc
        if self.title:
            start = self.title.end
        else:
            start = next((i for i, k in enumerate(doc.kinds) if k != "frontmatter"), 0)
        end = next(
            (h.start for h in doc.headings if not h.nested and h.level <= 2 and h.start >= start),
            len(doc.text),
        )
        subheadings = {i for h in doc.headings for i in range(h.start, h.end)}
        found: list[int] = []
        for i in range(start, end):
            words = doc.kinds[i] in ("paragraph", "html") and re.search(
                r"\w", html.unescape(doc.bare[i])
            )
            if words and i not in subheadings:
                found.append(i)
                if re.search(r"</(?:p|div)\s*>", doc.text[i], re.I):
                    break
            elif found:
                break
            elif i in doc.markers and i not in self.images and not self._header_follows(i, end):
                return range(i, i + 1)
        return range(found[0], found[-1] + 1) if found else range(start, start)

    def _header_follows(self, line: int, end: int) -> bool:
        """Whether a badge, or the banner the marker names, comes before the next paragraph."""
        written = "\n".join(self.written[line:end])
        marker = re.search(r"<!--\s*PROJECT:(.*?)-->", written, re.S)
        named = marker and re.search(r"\b(?:banner|logo)\b", marker[1], re.I)
        for i in range(line + 1, end):
            if self._badges(i) or named and self._banner(i):
                return True
            if self.doc.kinds[i] == "paragraph" and re.search(r"\w", self.doc.bare[i]):
                return False
        return False

    def check_missing_sections(self) -> None:
        if self.title is None:
            self.add(
                "section-missing", None, "No level-one title.",
                f"Add '# {self.repository}' at the top.",
            )
        for name in REQUIRED:
            if name in self.names or (self.docs_only and name in CODE_SECTIONS):
                continue
            title = name.capitalize()
            near = next(
                (h for h, n in zip(self.sections, self.names) if NEAR_MISSES.get(n) == name), None
            )
            if near:
                shown = visible(near.source, self.doc.definitions)
                fix = f"Rename the '{shown}' section (line {near.start + 1}) to '{title}'."
            else:
                fix = f"Add a '## {title}' section in its place."
            self.add("section-missing", None, f"Missing section '{title}'.", fix)

    def check_order(self) -> None:
        self._check_before_title()
        self._check_images()
        names = [NEAR_MISSES.get(n, n) for n in self.names]
        cut = names.index("license") if "license" in names else len(names)
        if cut + 1 < len(names):
            following = self.sections[cut + 1:]
            listed = ", ".join(f"'{visible(h.source, self.doc.definitions)}'" for h in following)
            self.add(
                "license-last", following[0].start, f"Sections follow License: {listed}.",
                "Move License to the end, or these sections before it.",
            )

        def misplaced(security: int) -> list[tuple[int, int]]:
            ranks = [
                security if n == "security" else RANKS.get(n, FREE_RANK) for n in names[:cut]
            ]
            found = []
            for i, rank in enumerate(ranks):
                before = [j for j in range(i + 1, cut) if ranks[j] < rank]
                if before:
                    found.append((i, max(before, key=lambda j: (ranks[j], j))))
            return found

        for i, j in min((misplaced(rank) for rank in SECURITY_RANKS), key=len):
            section, other = (
                visible(self.sections[k].source, self.doc.definitions) for k in (i, j)
            )
            self.add(
                "section-order", self.sections[i].start,
                f"'{section}' comes before '{other}', which belongs before it.",
                f"Move '{section}' after '{other}'.",
            )

    def _check_before_title(self) -> None:
        if self.title is None:
            return
        doc = self.doc
        offset = self.title.offset
        found = [
            doc.line_of(link.offset) for link in doc.links
            if link.image and link.offset < offset
        ]
        words = re.search(r"\S", doc.bare_source[:offset])
        if words:
            found.append(doc.line_of(words.start()))
        found.extend(
            i for i in range(self.title.start) if doc.kinds[i] in ("code", "frontmatter")
        )
        if found:
            self.add(
                "section-order", min(found), "Content comes before the title.",
                "Move it below the title.",
            )

    def _check_images(self) -> None:
        start = self.title.end if self.title else 0
        described = bool(self.description)
        badge_seen = False
        for i in range(start, self.description.start if described else self.first_section):
            if self._badges(i):
                badge_seen = True
            elif badge_seen and self._banner(i):
                self.add(
                    "section-order", i, "The banner comes after a badge.",
                    "Move the banner above the badges.",
                )
        if described:
            for i in range(self.description.stop, self.first_section):
                if self._badges(i):
                    self.add(
                        "section-order", i, "A badge comes after the short description.",
                        "Move the badge above the short description.",
                    )

    def check_license(self) -> None:
        section = self._section("license")
        if section is None or section.start in self.held:
            return
        text = self._read_text(range(section.end, self._section_lines(section).stop))
        identifiers = "|".join(re.escape(i) for i in SPDX_IDENTIFIERS)
        declared = self.manifest.get("license")
        identified = (
            re.search(rf"(?<![A-Za-z0-9])(?:{identifiers}|{SPDX_SHAPE})(?![A-Za-z0-9])", text)
            or re.search("|".join(map(re.escape, LICENSE_NAMES)), text, re.I)
            or re.search(r"(?<![A-Za-z0-9])UNLICENSED(?![A-Za-z0-9])", text)
            or re.search(r"(?i:SEE LICEN[SC]E IN)[ \t]+\S", text)
            or declared
            and re.search(rf"(?<![A-Za-z0-9]){re.escape(declared)}(?![A-Za-z0-9])", text, re.I)
        )
        missing = []
        if not identified:
            missing.append("identifier")
        if not self._owner(text):
            missing.append("owner")
        if missing:
            self.add(
                "license-content", section.start,
                f"License states no {' and no '.join(missing)}.",
                "State the SPDX identifier (or UNLICENSED, or SEE LICENSE IN <file>) and the "
                "owner, such as 'MIT © Jane Doe'.",
            )

    @staticmethod
    def _owner(text: str) -> bool:
        for marker in re.finditer(r"©|\([cC]\)|\bCopyright\b", text):
            line = text[marker.end():].split("\n")[0]
            skipped = re.match(
                r"(?:[ \t]|©|\([cC]\)|\bCopyright\b|\d{4}|present\b|[-–—,:.])*", line
            )[0]
            first = line[len(skipped):][:1]
            # "Copyright" alone is also an ordinary word: a name does not follow in lower case.
            bare = marker[0] == "Copyright" and not re.search(r"©|\([cC]\)|\d{4}", skipped)
            if first == "@" or first.isalpha() and not (bare and first.islower()):
                return True
        return any(m[1].isupper() for m in re.finditer(r"\b[Bb]y[ \t]+(\w)", text))

    def _read_text(self, lines: range) -> str:
        """Visible text of lines, one output line per paragraph or line of code."""
        output: list[str] = []
        block: list[str] = []
        for i in (*lines, None):
            kind = None if i is None else self.doc.kinds[i]
            if kind in (None, "code", "definition") or not self.doc.text[i].strip():
                if block:
                    output.append(visible("\n".join(block), self.doc.definitions))
                    block = []
                if kind == "code":
                    output.append(self.doc.text[i])
            else:
                block.append(self.doc.text[i])
        return "\n".join(output)

    def check_toc(self) -> None:
        toc = self._section("table of contents")
        if toc is None:
            count = len(self.doc.text)
            if count >= TOC_FROM_LINES:
                self.add(
                    "toc", None,
                    f"No Table of Contents in a file of {count} lines.",
                    "Add a '## Table of Contents' section linking every other level-two section.",
                )
            return
        if toc.start in self.held:
            return
        body = self._section_lines(toc)
        linked = set()
        for link in self.doc.links:
            if link.target and not link.image and self.doc.line_of(link.offset) in body:
                path, _, fragment = html.unescape(ESCAPE_RE.sub(r"\1", link.target)).partition("#")
                path = unquote(path.partition("?")[0])
                if not path or exact_path(self.readme.parent, path) == self.readme:
                    linked.add(unquote(fragment).removeprefix("user-content-"))
        for heading, anchor in zip(self.doc.headings, self.doc.anchors):
            if heading in self.sections and heading is not toc and anchor not in linked:
                name = visible(heading.source, self.doc.definitions)
                self.add(
                    "toc", toc.start, f"The table of contents does not link to '{name}'.",
                    f"Add a link to '#{anchor}'.",
                )

    def check_description(self) -> None:
        expected = self.manifest.get("description")
        long_manifest = bool(expected) and len(expected) > DESCRIPTION_LIMIT
        if long_manifest:
            self.add(
                "manifest-description-length", None,
                f"The manifest description is {len(expected)} characters, over "
                f"{DESCRIPTION_LIMIT}.",
                f"Shorten it to {DESCRIPTION_LIMIT} characters or fewer, then copy it into "
                "the README.",
            )
        lines = self.description
        if not lines:
            self.add(
                "description", None, "No short description under the title.",
                f"Add one paragraph of at most {DESCRIPTION_LIMIT} characters under the title, "
                "after the banner and badges, not as a quote.",
            )
            return
        if lines.start in self.held:
            return
        shown = self._read_text(lines).replace("\n", " ").strip()
        matches = bool(expected) and shown in (
            " ".join(expected.split()), visible(expected)
        )
        if len(shown) > DESCRIPTION_LIMIT and not (matches and long_manifest):
            self.add(
                "description", lines.start,
                f"The short description is {len(shown)} characters, over {DESCRIPTION_LIMIT}.",
                f"Shorten it to {DESCRIPTION_LIMIT} characters or fewer.",
            )
        if expected and not matches:
            self.add(
                "description-manifest", lines.start,
                f"The short description differs from the manifest description: "
                f"'{' '.join(expected.split())}'.",
                "Make both the same.",
            )

    def check_links(self) -> None:
        others: dict[Path, set[str] | None] = {}
        own = {*self.doc.anchors, *self.doc.ids}
        for link in self.doc.links:
            line = self.doc.line_of(link.offset)
            if line in self.held:
                continue
            if link.target is None:
                self.add(
                    "link", line, f"Undefined link reference [{link.label}].",
                    f"Define '[{link.label}]: <target>', or fix the label.",
                )
                continue
            target = html.unescape(ESCAPE_RE.sub(r"\1", link.target)).strip()
            if not target or EXTERNAL_RE.match(target):
                continue
            path, _, fragment = target.partition("#")
            path, _, query = path.partition("?")
            path, fragment = unquote(path), unquote(fragment)
            found = self.readme
            if path:
                base = self.root if path.startswith("/") else self.readme.parent
                named = Path(os.path.normpath(base / path.lstrip("/")))
                if self.in_repository and not named.is_relative_to(self.root):
                    continue  # outside the repository: GitHub resolves `../../issues`
                found = exact_path(base, path)
                if found is None:
                    self.add(
                        "link", line, f"Broken link: '{target}' does not exist.",
                        "Point to an existing file, with its exact letter case.",
                    )
                    continue
            anchor = fragment.removeprefix("user-content-")
            if (
                not anchor or anchor.lower() == "top" or anchor.startswith(":~:")
                or "plain=1" in query or found.suffix.lower() not in (".md", ".markdown")
                or not found.is_file()
            ):
                continue
            if found == self.readme:
                known = own
            else:
                if found not in others:
                    try:
                        other = read(found)
                        others[found] = {*other.anchors, *other.ids}
                    except OSError as error:
                        others[found] = None
                        self.notes.append(f"Anchors of {found} not checked: {error.strerror}.")
                known = others[found]
            if known is not None and anchor not in known:
                self.add(
                    "link", line, f"Broken anchor: '{target}' matches no heading.",
                    "Use the anchor of an existing heading.",
                )

    def check_placeholders(self) -> None:
        for line in self.doc.markers:
            self.add(
                "placeholder", line, "A PROJECT marker is left to fill.",
                "Replace the marker with the content it asks for.",
            )

    def check_title_name(self) -> None:
        title = self.title
        if title is None or title.start in self.held:
            return
        package = self.manifest.get("name", "")
        names = [n for n in (package, package.split("/")[-1], self.repository) if normal(n)]
        if not names:
            return
        wanted = {normal(n) for n in names}
        shown = visible(title.source, self.doc.definitions)
        aliases = re.findall(r"[_*]\(([^()]*)\)[_*]", title.source)
        after = self.description.stop if self.description else title.end
        long_description = "\n".join(
            self.doc.bare[i] for i in range(after, self.first_section)
            if self.doc.kinds[i] != "definition"
        )
        if (
            normal(shown) in wanted
            or any(normal(a) in wanted for a in aliases)
            or any(mentions(long_description, n) for n in wanted)
        ):
            return
        listed = ", ".join(f"'{n}'" for n in dict.fromkeys(names))
        self.add(
            "title-name", title.start,
            f"The title '{shown}' is neither the package nor the repository name ({listed}).",
            f"Use that name as the title, or add '_({names[0]})_' to it.",
        )


# --------------------------------------------------------------------------- #
# Command
# --------------------------------------------------------------------------- #

def locate(path: Path) -> tuple[str, Path | None, str | None]:
    """The status, the file and, when nothing can be checked, the reason."""
    os.lstat(path)  # a path that is absent or out of reach is an error
    only = "only a Markdown file named README.md is checked"
    if not path.is_dir():
        if path.name.lower() == "readme.md":
            return "checked", path, None
        return "unsupported", path, f"{path.name}: {only}."
    files = sorted(
        (p for p in path.iterdir() if not p.is_dir()),
        key=lambda p: (p.name != "README.md", p.name),
    )
    readme = next((p for p in files if p.name.lower() == "readme.md"), None)
    if readme:
        return "checked", readme, None
    # One extension at most: README.fr.md is a translation.
    other = next((p for p in files if re.fullmatch(r"(?i:readme)(\.[^.]+)?", p.name)), None)
    if other:
        return "unsupported", other, f"{other.name}: {only}."
    return "missing", None, f"No README.md in {path}."


def check(path: Path) -> dict:
    status, readme, message = locate(path)
    report = {
        "readme": str(readme) if readme else None,
        "status": status,
        "message": message,
        "documentation_only": False,
        "errors": 0,
        "warnings": 0,
        "findings": [],
        "rules": [],
        "notes": [],
    }
    if status != "checked":
        return report
    checker = Checker(readme)
    findings = checker.run()
    failed = {f.rule for f in findings}
    report.update(
        documentation_only=checker.docs_only,
        errors=sum(f.severity == "error" for f in findings),
        warnings=sum(f.severity == "warning" for f in findings),
        findings=[asdict(f) for f in findings],
        rules=[
            {"rule": rule, "severity": severity, "result": "fail" if rule in failed else "pass"}
            for rule, severity in RULES.items()
        ],
        notes=checker.notes,
    )
    return report


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Check one README.",
        epilog="Exit code: 0 no error, 1 errors, 2 not checked.",
    )
    parser.add_argument(
        "path", nargs="?", metavar="PATH",
        help="a README.md or its folder (default: the root of the current repository)",
    )
    parser.add_argument("--json", action="store_true", help="machine-readable output")
    args = parser.parse_args(argv)
    sys.stdout.reconfigure(errors="backslashreplace")

    try:
        if args.path is None:
            here = Path.cwd()
            path = repository_root(here) or here
        else:
            path = Path(os.path.abspath(args.path))
        report = check(path)
    except OSError as error:
        print(
            f"readme_check: cannot read {error.filename or args.path}: {error.strerror}",
            file=sys.stderr,
        )
        return 2

    if args.json:
        print(json.dumps(report, indent=2))
    elif report["status"] != "checked":
        print(f"{report['status']}: {report['message']}")
    else:
        readme = Path(report["readme"])
        here = Path.cwd()
        name = readme.relative_to(here) if readme.is_relative_to(here) else readme
        for f in report["findings"]:
            where = f"{name}:{f['line']}" if f["line"] else f"{name}"
            print(f"{f['severity']} {where} [{f['rule']}] {f['message']} Fix: {f['fix']}")
        print(f"{report['errors']} error(s), {report['warnings']} warning(s)")
        for note in report["notes"]:
            print(f"note: {note}", file=sys.stderr)
    if report["status"] != "checked":
        return 2
    return 1 if report["errors"] else 0


if __name__ == "__main__":
    sys.exit(main())
