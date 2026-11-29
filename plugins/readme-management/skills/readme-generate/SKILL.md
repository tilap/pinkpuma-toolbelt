---
name: readme-generate
description: >-
  Write a project's README from what its code and manifests show. Use when the user asks
  to create or generate a README, or to rewrite an existing one from scratch.
disable-model-invocation: true
metadata:
  plugin: readme-management
---

# README generate

Conventions: [../../CONVENTIONS.md](../../CONVENTIONS.md). Read them first.

Write a README that is true, from the project on disk.

## 1. Guard

If a README exists and the user did not ask to replace or rewrite it, stop and point to
`readme-maintain`. When rewriting, read the old one first: every fact it holds that is
still true is kept, moved to another file with a link, or listed in the report as dropped.

## 2. Collect the facts

Read before writing:

- the project's README rules, `AGENTS.md`, `CONTRIBUTING.md`, `LICENSE`, `docs/`;
- the manifest (`package.json`, `pyproject.toml`, `Cargo.toml`, `go.mod`): name,
  description, license, entry points, scripts, supported versions;
- the entry points and public API, the command-line definition, the configuration and
  environment variables;
- the CI workflows (how it is really installed, tested and released), tests and examples;
- `git remote -v` and, when available, `gh repo view`.

Then decide the project kind.

## 3. Write

Fill this skeleton, drop every optional section with nothing real to say, and never keep
a heading over an empty body.

````markdown
# <name>

<one line, under 120 characters>

<why it exists, what it does>

## Install

```sh
<install command>
```

## Usage

```sh
<the common case>
```

## Contributing

<where to ask, whether pull requests are accepted, what they require>

## License

<SPDX identifier> © <owner>
````

Add the table of contents when the file reaches 100 lines.

Facts that only the owner can give (license of a project without one, whether
contributions are accepted, who maintains it) become `TODO: <question>`. Never pick a
license.

The short description is the manifest's when that one is accurate and fits. Otherwise
write the right one in the README and report the manifest and GitHub descriptions to
align; change them only if the user asks.

## 4. Check

Run the checker from the Conventions and fix every finding that is not waived. Run the
examples that are safe to run locally; say which ones were only checked by reading.

## Report

The project kind, what was written, every `TODO` left with the question to answer, the
descriptions to align, and what was not run. Do not commit unless the user asks.
