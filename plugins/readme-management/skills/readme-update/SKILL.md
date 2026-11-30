---
name: readme-update
description: >-
  Generate a missing project README or maintain an existing one against a Standard Readme
  based structure and the code. Use when the user asks to create, write, update or fix a
  README. Also use it without being asked after every code change that affects install,
  commands, usage, API or license, such as renaming a package script. Use it even when the
  repository has no README or nothing seems to need an edit: the skill decides that and
  reports it. Writes without asking for approval and never commits.
metadata:
  plugin: readme-management
---

# README update

Rules, placeholders, the audit procedure, report format and verdicts:
[../../CONVENTIONS.md](../../CONVENTIONS.md). Read them first.

## Scope

- One run handles **one** README: the one at the root of the repository, or the one at the
  given path. Never search recursively.
- The target is `README.md`. With only a non-Markdown README (such as `README.rst`), or a
  path naming another file: say the format is unsupported, name the file, and **write
  nothing**.
- A translation file (such as `README.fr.md`) is never read as the target, written or
  deleted.
- **Never commit.**

## Mode

- **Asked**: the user asks for the README to be created, updated or fixed, or asks another
  documentation skill for the documentation and that run leads here.
- **On its own**: you run this skill after a change that affects what the README describes
  (install, commands, usage, API, license), or through a documentation run that started on
  its own.

When in doubt, on its own.

|                        | Asked                                                                                      | On its own                                                                                         |
| ---------------------- | ------------------------------------------------------------------------------------------ | -------------------------------------------------------------------------------------------------- |
| Approval               | None: write, then report                                                                   | None: write, then report                                                                           |
| Missing README         | Generate it                                                                                | Do not create it; report the absence                                                               |
| Existing README        | Fix every error, reorganising as needed; a fact that cannot be found becomes a placeholder | Edit only the passages the change affects; no reorganising                                         |
| Non-English README     | Translate and reorganise it without losing content                                         | Update the affected passages in the file's language, translate nothing, report the `english` error |
| Other non-conformities | Fix them                                                                                   | Report them, leave them as they are                                                                |

## Content rules

- **Lose no content**: move, merge or translate it. Remove it only when the code
  contradicts it, and report each removal.
- **Be accurate**: verify what you write or change against the code. Each correction is
  backed by a `file:line`.
- **Invent no fact.** A fact that cannot be found in the repository (license owner,
  maintainer, contribution policy) gets the placeholder
  `<!-- PROJECT: what is missing -->`, named in the report. See "Placeholders" and
  "License owner" in the Conventions. This covers examples too: write no command, option
  or sample output that the repository does not support.
- Never create `LICENSE` or `CONTRIBUTING.md`.
- A generated README is written in English.
- **Short description**: when a manifest in the README's folder declares a description
  ("Manifest" in the Conventions), use it. One over 120 characters is copied as is: a
  warning, not an error. A description you replace keeps its facts in the long description.
- Never modify a manifest or the GitHub description.
- Add no Standard Readme badge.
- A README that is conforming and that no change affects is left untouched: no diff.
  Warnings alone never cause an edit.

## Run

1. **Audit** as "Auditing" in the Conventions says, and keep the error count. For a given
   `README.md` path that does not exist, audit its folder.
   - `unsupported`: report it and stop (see "Scope").
   - `missing`: asked, generate the README, following "Section order", from the facts of
     the repository; on its own, report the absence and stop.
2. **Act** according to the mode and the content rules. After a change, read its diff to
   find the passages it affects.
3. **Audit again.** Asked: fix and audit again until the only errors left are
   `placeholder`. On its own: correct what your edit broke, and nothing else.
4. **Report.**

## Report

In the conversation: the whole report of "Report" in the Conventions for the last audit,
starting with its verdict line. After it, add:

- the error count before and after (a generated README has no count before: say it was
  missing);
- the files written, or none;
- each placeholder, with what is missing;
- each correction and each removal, with its `file:line`;
- what was left as it is.

Without Python 3.11 or later, say the structure is "not verified", give no `conforming`
verdict, and say that the error counts cover the skill rules only.
