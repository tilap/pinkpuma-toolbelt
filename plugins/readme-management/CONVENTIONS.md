# README conventions

Shared by every skill in this plugin. Read this once; each `SKILL.md` links back here
instead of repeating it. The structure is inspired by
[Standard Readme](https://github.com/RichardLitt/standard-readme/blob/main/spec.md),
which is written for open-source libraries.

## Precedence

1. A rule the project states about its README (in `AGENTS.md`, `CLAUDE.md`,
   `CONTRIBUTING.md` or an equivalent) wins over this file.
2. Then this file.

A finding that contradicts a project rule is **waived**: name the rule, leave the README
as it is.

## What a README is for

It lets someone decide whether the project is for them, install it, and use it, without
reading the code. Reference material that a first-time reader does not need moves to
`docs/` or a dedicated file, and the README links to it.

## Sections, in order

| Section             | Required                           | Content                                                                                                  |
| ------------------- | ---------------------------------- | -------------------------------------------------------------------------------------------------------- |
| Title (`#`)         | yes                                | The repository, folder and package name. Another title adds the name as `_(name)_`                       |
| Banner              | no                                 | One local image, right after the title, no heading                                                       |
| Badges              | no                                 | One per line, no heading. Only badges that tell the reader something they act on                         |
| Short description   | yes                                | One line under 120 characters, not a quote. Same text as the package manifest and the GitHub description |
| Long description    | no                                 | A few paragraphs, no heading: what it does and why it exists                                             |
| `Table of Contents` | from 100 lines                     | Links to every `##` section that follows it                                                              |
| `Security`          | no                                 | Here only when a reader must see it first, otherwise among the other sections                            |
| `Background`        | no                                 | Motivation, concepts, related work                                                                       |
| `Install`           | yes, except documentation projects | A code block that installs it. Unusual prerequisites in a `Dependencies` subsection                     |
| `Usage`             | yes, except documentation projects | A code block of the common case. A `CLI` subsection when there is a command line; show the import too when it is a library |
| Other sections      | no                                 | Zero or more, each with its own precise title                                                            |
| `API`               | no                                 | Exported functions and objects, or a link to `API.md`                                                    |
| `Maintainers`       | no                                 | Who to contact, with one way to reach each                                                               |
| `Thanks`            | no                                 | `Thanks`, `Credits` or `Acknowledgements`                                                                |
| `Contributing`      | yes                                | Where to ask questions, whether pull requests are accepted, what they require                            |
| `License`           | yes, last                          | SPDX identifier (or `UNLICENSED`, or `SEE LICENSE IN <file>`) and the owner                             |

A section doing the job of a standard one under another title (`Quick start` for
`Usage`) is a **rename**, not a missing section. Never add a second one beside it.

## Adapting to the project

Decide the kind from what is on disk, and say which one was chosen:

| Kind                  | Signals                                           | Differences                                                                    |
| --------------------- | ------------------------------------------------- | ------------------------------------------------------------------------------ |
| Library or CLI        | `bin`, `exports`, a published package             | The table as is                                                                |
| Application, service  | A server, a deployment config, no published package | `Install` means setting it up locally; `Usage` means running it                |
| Collection, monorepo  | Several packages or plugins                       | The root README says what each part is and links to it; details stay with the part |
| Documentation project | No functional code                                | `Install` and `Usage` optional: pass `--docs-only` to the checker              |

`Contributing` may be waived for a project that takes no outside contribution, when the
user or a project rule says so. `License` is never waived: a closed project states
`UNLICENSED`.

## Writing

- Every command, path, option, version and link is verified against the project. A fact
  that cannot be verified is not written: leave `TODO: <what is missing>` and report it.
- Examples can be copied and run as they are. Lint them like the rest of the code.
- Present tense: what the project does, no roadmap and no history (that is the changelog
  and the issue tracker).
- Keep the language of the existing README. A new one is in English unless a project rule
  says otherwise. In another language, the section titles are translated.
- Keep the author's voice. Change what is wrong or missing, not what is merely phrased
  differently.

## Checker

[`scripts/readme_check.py`](scripts/readme_check.py) decides the mechanical rules:

```bash
python3 scripts/readme_check.py --project <project directory> --json
```

The path to the script is relative to this file; `--project` is the directory holding the
README (a package directory in a monorepo). Options: `--docs-only`, and `--readme <file>`
for another file such as `README.fr.md`.

It checks the file name, title, short description, section titles, presence and order,
code blocks in `Install` and `Usage`, the table of contents, the License statement against
`package.json`, local links and anchors, leftover placeholders, and `run` commands naming
a script `package.json` lacks.

It matches English section titles: on a README in another language, judge the structure
findings by meaning. It does not check:

- that the text is true (commands, options, behavior);
- external links;
- the GitHub description, or a description in a manifest other than `package.json`;
- the banner, the badges, and the quality of the prose.

Those belong to the skill running the check. A clean run is not a good README.
