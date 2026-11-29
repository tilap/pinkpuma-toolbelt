# readme-management

```
/plugin install readme-management --marketplace tilap/pinkpuma-toolbelt
```

Audit, generate, and maintain a project's README. The structure is inspired by
[Standard Readme](https://github.com/RichardLitt/standard-readme), adapted to
applications, monorepos and closed projects; a README rule stated by the project wins.

## Skills

| Skill                                                 | Use when                              | Writes | Runs                  |
| ----------------------------------------------------- | ------------------------------------- | ------ | --------------------- |
| [readme-audit](skills/readme-audit/SKILL.md)          | Finding what is wrong or missing      | no     | on request or by name |
| [readme-generate](skills/readme-generate/SKILL.md)    | There is no README, or it is rewritten | yes    | by name only          |
| [readme-maintain](skills/readme-maintain/SKILL.md)    | The code moved, or an audit is applied | yes    | by name only          |

```
/readme-management:readme-audit
/readme-management:readme-generate
/readme-management:readme-maintain
```

The rules the three skills share are in [CONVENTIONS.md](CONVENTIONS.md).

With [project-docs](../project-docs) installed too, `project-docs` covers the whole
documentation set; these skills go deeper on the README alone.

## Tooling

[`scripts/readme_check.py`](scripts/readme_check.py) is a deterministic, stdlib-only
Python checker for the mechanical rules (sections, short description, table of contents,
local links and anchors, license, `run` commands). It uses no model and no network, and
exits with `1` on an error. Run its test suite with
`python3 tests/readme_check_test.py`.
