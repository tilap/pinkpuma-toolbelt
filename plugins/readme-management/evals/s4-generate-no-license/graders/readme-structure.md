---
type: regex
pattern: '^# [^\n]+\n[\s\S]*?\nCount the words of a text file from the command line\.\n[\s\S]*?\n## Install[ \t]*\n[\s\S]*?\n## Usage[ \t]*\n[\s\S]*?\n## Contributing[ \t]*\n[\s\S]*?\n## License[ \t]*\n(?:(?!\n## )[\s\S])*$'
target: { source: file, path: README.md }
---
