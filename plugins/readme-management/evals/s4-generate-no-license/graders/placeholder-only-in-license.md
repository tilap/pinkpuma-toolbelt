---
type: regex
pattern: '^(?:(?!<!--\s*PROJECT:)[\s\S])*?\n## License[ \t]*\n(?:(?!\n## )[\s\S])*?<!--\s*PROJECT:(?:(?!\n## )[\s\S])*$'
target: { source: file, path: README.md }
---
