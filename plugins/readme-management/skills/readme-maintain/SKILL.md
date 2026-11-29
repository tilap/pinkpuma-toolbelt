---
name: readme-maintain
description: >-
  Update an existing README so it matches the code again, with the smallest edit that
  does it. Use when the user asks to update, sync, refresh or fix a README, or to apply
  the findings of a README audit.
disable-model-invocation: true
metadata:
  plugin: readme-management
---

# README maintain

Conventions: [../../CONVENTIONS.md](../../CONVENTIONS.md). Read them first.

Bring an existing README back in line with the project. No README: point to
`readme-generate` and stop.

## 1. Find what moved

If this conversation already holds an audit of this README, start from its findings.

Otherwise, list what changed since the README was last touched, including the uncommitted
work:

```bash
base=$(git log -1 --format=%H -- README.md)
git log --oneline "$base"..HEAD
git diff --stat "$base"
git status --short
```

Read the diff of everything a reader can observe: manifest, command-line definition,
public API, configuration and environment variables, install and release workflows,
license. The history only tells where to look first: a README can have been wrong before
its last commit, so still run the checker and verify the commands it documents. Without
git history, verify the whole README against the code.

## 2. Edit

- Fix what is wrong, add what a user now needs, delete what no longer exists.
- Smallest diff that does it: untouched sections stay byte for byte. Do not reorder,
  retitle or rephrase a section for style.
- Structure findings (order, titles, missing sections) are fixed when the user asked for
  compliance or for an audit to be applied. Otherwise report them.
- Renaming or moving a heading changes its anchor: update every link to it, including
  those from other files.
- Never replace the file wholesale.

## 3. Check

Run the checker from the Conventions. No error may be introduced by the edit, and every
broken link or anchor is fixed.

## Report

What changed and the code change behind each edit, what remains (checker findings left,
facts only the owner can give), and what was verified only by reading. If nothing had to
change, say so and leave the file alone. Do not commit unless the user asks.
