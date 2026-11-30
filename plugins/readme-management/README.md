# readme-management

```
/plugin install readme-management --marketplace tilap/pinkpuma-toolbelt
```

Audit, generate, and maintain a project README against a structure based on
[Standard Readme](https://github.com/RichardLitt/standard-readme). An audit gives a verdict
per rule, with the line and the fix, and modifies nothing. An update writes the README
without asking for approval, invents no fact, never commits, and audits before and after.

## Skills

| Skill                                          | Use when                                                                                                        |
| ---------------------------------------------- | --------------------------------------------------------------------------------------------------------------- |
| [readme-audit](skills/readme-audit/SKILL.md)   | Checking what is wrong or missing in a README                                                                   |
| [readme-update](skills/readme-update/SKILL.md) | Creating, updating or fixing a README, when asked or after a change to install, commands, usage, API or license |

The rules, the audit procedure and the report format are in
[CONVENTIONS.md](CONVENTIONS.md).

## Tooling

[`scripts/readme_check.py`](scripts/readme_check.py) is a deterministic, read-only checker
for the mechanical rules (sections and their order, short description, table of contents,
local links and anchors, license statement, placeholders). It needs Python 3.11 or later,
uses the standard library only, and makes no model or network call.

```bash
python3 scripts/readme_check.py [PATH] [--json]
```

It exits with `0` without error, `1` with errors, `2` when nothing was checked. Run its test
suite with `python3 tests/readme_check_test.py`.

The behaviour of the skills is covered by the cases in [evals/](evals). They make real
model calls; run them from the repository root:

```bash
claude plugin eval plugins/readme-management --scaffold --allow-tools Write Edit Bash --no-publish
```
