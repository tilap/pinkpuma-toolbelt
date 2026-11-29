# pinkpuma-toolbelt

A marketplace of [Claude Code](https://code.claude.com) and [Cursor](https://cursor.com)
plugins for everyday development work.

The plugins cover git conventions, project documentation, README management, and automated
npm publish.

Every plugin ships as a single source shared by both tools — see
[HOWTO.md](HOWTO.md) for how that works and how to add to it.

## Install

### Claude Code

Register this repository as a marketplace, then enable the plugins you want:

```bash
claude plugin marketplace add tilap/pinkpuma-toolbelt
claude plugin install git-workflow@pinkpuma-toolbelt
```

To enable a plugin for every project on one machine, run the commands above once; they
write to `~/.claude/settings.json`. To enable a plugin for one project only — so anyone
who clones it gets the same tools — run the install with `--scope project` instead and
commit the `.claude/settings.json` it writes:

```bash
claude plugin marketplace add tilap/pinkpuma-toolbelt --scope project
claude plugin install git-workflow@pinkpuma-toolbelt --scope project
```

This repository is public: installing from it needs no collaborator access.

### Cursor

Each plugin ships a `.cursor-plugin/plugin.json` beside its Claude Code manifest. Add a
plugin from Cursor's plugin manager by pointing it at `plugins/<name>/`.

### agent-deck

```sh
npx @toolmesh/agent-deck add tilap/pinkpuma-toolbelt@git-workflow
npx @toolmesh/agent-deck add tilap/pinkpuma-toolbelt@project-docs
npx @toolmesh/agent-deck add tilap/pinkpuma-toolbelt@npm-publish
npx @toolmesh/agent-deck add tilap/pinkpuma-toolbelt@readme-management
```

To pin a tagged release, add `--ref <plugin>-v<version>`.

## Usage

An installed skill is invoked as a slash command, `/<plugin>:<skill>`. For example, with
`readme-management` installed:

```
/readme-management:readme-audit
```

Each plugin folder, linked in the table below, has a `README.md` listing its skills.

## Plugins

| Plugin                                         | Purpose                                                                                  |
| ---------------------------------------------- | ---------------------------------------------------------------------------------------- |
| [git-workflow](plugins/git-workflow)           | Conventional commit messages, branch names, PR descriptions, changelog entries           |
| [project-docs](plugins/project-docs)           | Scaffold and keep a project's documentation current, sized to the project                |
| [npm-publish](plugins/npm-publish)             | Audit and set up automated npm releases (GitHub Actions + Trusted Publishing)            |
| [readme-management](plugins/readme-management) | Audit, generate, and maintain a project README against a Standard Readme based structure |

## Contributing

See [HOWTO.md](HOWTO.md) for structure, the full **create / change / remove / release**
workflow (including developing against a local clone), and the compatibility rules that
keep every plugin working on both Claude Code and Cursor. See [AGENTS.md](AGENTS.md) for
the rules an AI agent must follow when working in this repository.

## License

[MIT](LICENSE) © 2026 Julien La Vinh
