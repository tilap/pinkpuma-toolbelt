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

Rules, the audit procedure, report format and verdicts:
[../../CONVENTIONS.md](../../CONVENTIONS.md). Read them first.

Audit **one** README: the one at the path the user gives, otherwise the one at the root of
the repository. **Modify nothing, write no file, never commit.** The result is a report in
the conversation.

## 1. Audit

Follow "Auditing" in the Conventions. On `missing` or `unsupported`, say which, with the
message (for an unsupported format, name the file), and stop.

## 2. Report

Follow "Report" in the Conventions: verdict, errors, warnings, not checked, passed.
