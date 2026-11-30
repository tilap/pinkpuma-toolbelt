# README conventions

Shared by the skills of this plugin. Read it once; each `SKILL.md` links here instead of
repeating it.

The standard is [Standard Readme](https://github.com/RichardLitt/standard-readme/blob/main/spec.md)
with the deviations written here. The rules below are the whole set: other Standard Readme
requirements (a code block in `Install` and `Usage`, a `CLI` subsection, a local banner,
one badge per line) are not rules.

## The file

- Only a file named `README.md`, in any letter case, is checked. One README per run, never
  a recursive search.
- Translation files such as `README.fr.md` are never checked or picked.
- A folder without a README is `missing`. A folder holding only a README in another format
  (`README.rst`), or a path naming a file other than `README.md`, is `unsupported`.

## Section order

| Position                                        | Required       | Heading            |
| ----------------------------------------------- | -------------- | ------------------ |
| Title                                           | yes            | `#`                |
| Banner                                          | no             | none               |
| Badges                                          | no             | none               |
| Short description                               | yes            | none               |
| Long description                                | no             | none               |
| `Table of Contents`                             | from 100 lines | `##`               |
| `Security`                                      | no             | `##`               |
| `Background`                                    | no             | `##`               |
| `Install`                                       | yes            | `##`               |
| `Usage`                                         | yes            | `##`               |
| Free extra sections                             | no             | `##`               |
| `API`                                           | no             | `##`               |
| `Maintainers` or `Maintainer`                   | no             | `##`               |
| `Thanks`, `Credits` or `Acknowledgements`       | no             | `##`               |
| `Contributing`                                  | yes            | `##`               |
| `License`                                       | yes, last      | `##`               |

- Optional sections may be omitted. Titles are matched case-insensitively.
- `Security` is accepted at its slot or among the free sections.
- The short and long descriptions lie before the first level-two heading.
- A **badge** is an image with an external address containing `badge` or `shields.io`,
  linked or not.
- A **banner** is a line holding only a local image, before the short description.
- `Install` and `Usage` are not required in a **documentation-only repository**: every file
  of the repository (the nearest folder holding `.git`, else the README's folder),
  skipping `.git`, `.github` and `node_modules`, is documentation (`.md`, `.markdown`,
  `.mdx`, `.txt`, `.rst`, `.adoc`, `.pdf`), an image or a font, or a repository meta file
  (`LICENSE`, `NOTICE`, `AUTHORS`, `CODEOWNERS`, `CNAME`, `.gitignore`, `.gitattributes`,
  `.editorconfig`, `.DS_Store`).

## Checker rules

Decided by [`scripts/readme_check.py`](scripts/readme_check.py).

| Rule                          | Severity | Reported when                                                                                   |
| ----------------------------- | -------- | ----------------------------------------------------------------------------------------------- |
| `section-missing`             | error    | There is no level-one title, or a required section is missing                                    |
| `section-order`               | error    | Something is out of place (see below)                                                            |
| `license-last`                | error    | A level-two section follows `License`                                                            |
| `license-content`             | error    | `License` states no identifier or no owner                                                       |
| `toc`                         | error    | A file of 100 lines or more has no `Table of Contents`, or one does not link to every other level-two section, at any length |
| `description`                 | error    | There is no short description, or it is longer than 120 characters of visible text               |
| `description-manifest`        | error    | The short description differs from the manifest description                                     |
| `link`                        | error    | A local link or anchor is broken                                                                 |
| `placeholder`                 | error    | A `<!-- PROJECT: … -->` marker is left, one finding per marker                                   |
| `title-name`                  | warning  | The title names neither the package nor the repository, and nothing explains it                  |
| `manifest-description-length` | warning  | The manifest description is over 120 characters                                                  |

- `section-missing`: a near-miss title (`Installation`, `Licence`, `Contribute`) still
  counts as missing, with a fix saying to rename it, and is ordered as the section it
  stands for.
- `section-order`: anything before the title (a banner or badge included) other than
  comments and HTML-only lines holding no image; a banner after a badge; a badge after the
  short description and before the first level-two heading; level-two sections out of
  order, one finding per section that has a later section belonging before it. `License` and
  any section following it are left to `license-last`.
- `license-content`: an identifier is an SPDX identifier (a built-in list of common ones,
  and the `Name-x.y` shape), a common license full name, the manifest's license value,
  `UNLICENSED`, or `SEE LICENSE IN <file>`. An owner is a name after `©`, `(c)` or
  `Copyright` (years in between allowed; after `Copyright` alone, with no symbol or year,
  a lower-case word is not a name), or `by` followed by a capitalized name.
  Writing that name follows "License owner".
- `description`: the short description is the first paragraph after the title, past banner
  and badges. A quote starting with `>` does not count. A description equal to a manifest
  description over 120 characters is not too long.
- `description-manifest`: both are compared as visible text, surrounding spaces ignored. It
  is not reported without a short description.
- `link`: inline, reference-style (an undefined reference included), image and HTML
  `href`/`src` links, and anchors in linked Markdown files. File names are compared with
  their exact letter case; a leading `/` is the repository root. External links, paths
  leading outside the repository (`../../issues`) and anything in code are ignored.
  Without a repository, every local path is checked.
- `title-name`: the title equals neither the package name (with or without its npm scope)
  nor the repository name, there is no `_(name)_` in it, and the long description (after
  the short description, before the first level-two section) mentions none of these names.
  Names are compared lower-cased, letters and digits only.
- **Manifest**: `package.json`, `pyproject.toml` (`[project]`, else `[tool.poetry]`) or
  `Cargo.toml` (`[package]`) in the README's folder. Name, description and license each
  come from the first of these, in this order, that declares it as text. Without a
  manifest there is no comparison. A manifest that cannot be parsed is ignored and named in
  the checker's notes.
- **Repository name**: for a README at the repository root, the last segment of the
  `origin` URL in the git configuration (from a worktree too), without `.git`; else the
  folder name. For a README in a subfolder, its folder name.

## Skill rules

Judged by the skill running the audit, which reads the project (see "Auditing").

| Rule                 | Severity | Reported when                                                                                          |
| -------------------- | -------- | ------------------------------------------------------------------------------------------------------ |
| `accuracy`           | error    | A statement is contradicted by the code (command, path, option), each proven by a `file:line`; for an absent command, the `file:line` of the place that would declare it |
| `english`            | error    | The README is not in English                                                                           |
| `github-description` | warning  | Root README only: the short description differs from the GitHub description, compared as visible text, surrounding spaces ignored |

## License owner

A skill writes a license owner only when a license file (`LICENSE`, `LICENCE`, `COPYING`,
`NOTICE`) or a copyright statement of the repository names it. A manifest `author`, a
commit author and the account owning the repository name no license owner: without one of
the first, the owner is a fact that cannot be found.

## Never checked

`badge` (never required nor suggested), `external-links`, `code-examples` (linting).

## Placeholders

A `<!-- PROJECT: … -->` comment marks content left to fill. It is a `placeholder` error
outside code blocks and inline code; written in code, it is ignored and hides nothing
after it.

A marker under the title stands for the short description, unless a badge follows it
before the next paragraph, or it names a banner or a logo (`<!-- PROJECT: banner -->`)
and that banner follows it.

A title, short description or level-two section holding a marker is **held**: it produces
only the `placeholder` error and gets no other finding about its content, from the checker
or a skill (no `title-name`, `description`, `description-manifest`, `license-content`,
`toc`, `link`, `accuracy`, `english` or `github-description` finding from inside it).
`section-missing`, `section-order` and `license-last` concern the presence or place of a
heading and still apply.

## Auditing

How every skill of this plugin audits a README. Verify by reading: never run an install,
build, publish or other command that can change something.

### 1. Run the checker

From the audited project:

```bash
python3 scripts/readme_check.py [PATH] --json
```

The script path is relative to this file: resolve it from wherever the plugin was loaded,
not from the audited project. Pass `PATH` only when the user names a README or a folder.
The script needs Python 3.11 or later, uses the standard library only, reads files, writes
nothing and uses no network. `PATH` is a `README.md` or a folder; without it, the nearest
parent of the current directory holding `.git`, else the current directory.

Exit code: `0` checked with no error, `1` checked with errors, `2` not checked (missing,
unsupported, unreadable, bad usage, Python older than 3.11).

With `--json` the output is `readme`, `status` (`checked`, `missing`, `unsupported`),
`message`, `documentation_only`, `errors`, `warnings`, `findings` (`rule`, `severity`,
`line`, `message`, `fix`; `line` is null for something absent), `rules` (every checker rule
with `pass` or `fail`) and `notes`. An unreadable README, bad usage and an old Python give
a message on standard error instead.

- `status` is `checked`: keep every finding, with its rule, line and fix. Read `rules` and
  `notes` with "Report", which says when a rule marked `pass` is listed as not checked.
  Then judge the skill rules.
- `status` is `missing` or `unsupported`: there is nothing to judge. The skill says what
  follows.
- No JSON, because Python is older than 3.11 or absent: retry with another installed Python
  3.11 or later. Without one, follow "Without Python 3.11 or later": find the README
  yourself. When "The file" makes it `missing` or `unsupported`, the line above applies;
  else judge the skill rules.
- No JSON for another reason: quote the message. Correct the call if it was wrong; if the
  README cannot be read, say so and stop.

### 2. Judge the skill rules

Read the whole README. Leave out the sections held by a placeholder.

- `accuracy`: verify every statement about commands, paths and options against the project:
  manifests, scripts, source, configuration, CI workflows. A command that does not exist is
  proven by the `scripts` block of `package.json` for `npm run lint`, the targets of a
  `Makefile`, the argument parser for an unknown option. Without a `file:line` proof there
  is no finding.
- `english`: give the line of the first passage in another language. Code, names and
  quoted output do not count.
- `github-description`: only when GitHub's command-line client is present and reaches
  GitHub. Read the description, from the repository, and compare it with the short
  description:

  ```bash
  gh repo view --json description
  ```

  Never change it on GitHub. When it cannot be read, the rule is not checked.

## Report

In the conversation only. An audit and an update report in the same form: these five parts,
all of them, in this order. A part with nothing to list says "none".

1. **Verdict**: the first line of the report, `Verdict: conforming` when there is no error,
   `Verdict: not conforming` otherwise. Write these words exactly, in English whatever the
   language of the conversation, and never paraphrase them. Warnings do not change the
   verdict.
2. **Errors**: each with its rule, line and fix.
3. **Warnings**: each with its rule, line and fix.
4. **Not checked**: the never-checked items, and every rule that could not be checked, with
   the reason.
5. **Passed**: the rules that passed.

A finding without a line (something absent, or about the manifest) says so. A rule that
could not be checked is listed as not checked, never as passed:

- `github-description`, without GitHub's command-line client or a reachable GitHub, or for
  a README outside the repository root;
- every checker rule, without Python 3.11 or later;
- `description-manifest` and `manifest-description-length`, when the checker ignored a
  manifest (named in its notes), even though it marks them `pass`; a finding it still
  reports for one of them stands;
- `description-manifest` and `github-description`, without a short description;
- a rule whose only subject is held by a placeholder (`title-name` for the title;
  `description`, `description-manifest` and `github-description` for the short
  description; `license-content` for `License`; `toc` for the table of contents).

A `missing` README or an `unsupported` format is said as such, with no verdict. Nothing is
written for an unsupported format.

### Without Python 3.11 or later

The structure is **not verified**, so the verdict is never `conforming`:
`Verdict: not conforming` when a skill rule found an error, else `Verdict: not verified`.
