---
name: readme-audit
description: >-
  Audit a project's README: structure, broken links, and whether its commands, paths and
  claims still match the code. Read-only report. Use when the user asks to audit, review,
  check or score a README, or asks what is wrong or missing in it.
metadata:
  plugin: readme-management
---

# README audit

Conventions: [../../CONVENTIONS.md](../../CONVENTIONS.md). Read them first.

Report what is wrong with a README. **Change nothing**: fixing is the `readme-maintain`
skill, writing one from scratch is `readme-generate`.

## 1. Frame

- The project directory is the path the user gives, otherwise the current one. In a
  monorepo, audit the root README unless a package is named.
- Read the project's own README rules (see Precedence) and decide the project kind.
- No README: say so, point to `readme-generate`, stop.

## 2. Mechanical check

Run the checker from the Conventions, with `--json`. Read each finding against the file
before reporting it: waive the ones a project rule contradicts, and turn a "missing"
section that exists under another title into a rename.

## 3. Truth

This is what the checker cannot do, and what matters most. Read the whole README and
verify each claim against the project:

- every command, flag, environment variable and configuration key against the source,
  the manifest, the CI workflows and the `--help` output when it is cheap and harmless to
  get;
- every path, file name, version and prerequisite;
- every code example against the actual API;
- features described that the code no longer has, and features a user needs that the
  README never mentions.

Never run an install, publish, deploy or other command that changes something just to
verify it. Say it was checked by reading.

## 4. What the checker skips

- External links: request each one (`curl -sSIL -o /dev/null -w '%{http_code}' <url>`,
  retry with a `GET` when `HEAD` is refused). A link that cannot be reached is reported as
  unverified, not as broken. Skip private, local and example addresses.
- The short description against the GitHub description
  (`gh repo view --json description`) and against a non-npm manifest.
- Reading as a newcomer: can they tell what this is, whether it is for them, install it
  and get a first result? Is anything long that belongs in `docs/`?

## Report

1. **Verdict** in one line: `Accurate`, `Needs fixes` or `Misleading` (following it would
   fail or mislead), with the project kind.
2. **Findings**, most harmful first: wrong, then broken, then missing, then structure and
   style. For each: the README line, what is wrong, the evidence (`file:line` or command
   output), and the exact fix.
3. **Waived**, with the project rule that waives it.
4. **Not verified**, with why.

Report only what you checked. No finding without evidence.
