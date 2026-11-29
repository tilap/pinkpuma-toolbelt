---
name: readme-audit
description: >-
  Audit one project README against a Standard Readme based structure and against the code:
  a verdict per rule, with line and fix. Read-only. Use when the user asks to audit,
  review or check a README, whether it conforms, or what is wrong or missing in it.
metadata:
  plugin: readme-management
---

# README audit

Rules, placeholders, report format and verdicts:
[../../CONVENTIONS.md](../../CONVENTIONS.md). Read them first.

Audit **one** README: the one at the path the user gives, otherwise the one at the root of
the repository. **Modify nothing, write no file, never commit.** The result is a report in
the conversation. Verify by reading: never run an install, build, publish or other command
that can change something.

## 1. Run the checker

From the audited project:

```bash
python3 ../../scripts/readme_check.py [PATH] --json
```

`../../scripts/readme_check.py` is relative to this file: resolve it from wherever this
skill was loaded, not from the audited project. Pass `PATH` only when the user names a
README or a folder.

- `status` is `checked`: keep every finding, with its rule, line and fix. Read `rules` and
  `notes` with "Report" in the Conventions, which says when a rule marked `pass` is listed
  as not checked. Then go to step 2.
- `status` is `missing` or `unsupported`: say which, with the message (for an unsupported
  format, name the file), and stop. Write nothing.
- No JSON, because Python is older than 3.11 or absent: retry with another installed Python
  3.11 or later. Without one, follow "Without Python 3.11 or later" in the Conventions:
  find the README yourself (only `README.md` is audited; missing and unsupported are said
  as above), then go to step 2.
- No JSON for another reason: quote the message. Correct the call if it was wrong;
  if the README cannot be read, say so and stop.

## 2. Judge what the checker cannot

Read the whole README. Leave out the sections held by a placeholder.

### `accuracy`

Verify every statement about commands, paths and options against the project: manifests,
scripts, source, configuration, CI workflows.

- Report a statement only when the code contradicts it, and prove it with a `file:line`.
- For a command that does not exist, give the `file:line` of the place that would declare
  it: the `scripts` block of `package.json` for `npm run lint`, the targets of a
  `Makefile`, the argument parser for an unknown option.
- Without such a proof there is no finding.

### `english`

Report a README that is not written in English, with the line of the first passage in
another language. Code, names and quoted output do not count.

### `github-description`

Only for the README at the repository root, and only when GitHub's command-line client is
present and reaches GitHub. Read the description, from the repository:

```bash
gh repo view --json description
```

Compare it with the short description. Never change it on GitHub. When this cannot be done,
list the rule as not checked with the reason.

## 3. Report

Follow "Report" in the Conventions: verdict, errors, warnings, not checked, passed.
