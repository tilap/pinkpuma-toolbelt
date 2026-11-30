---
type: regex
pattern: '^(?:(?!\n## )[\s\S])*(?:\n## Table of Contents[ \t]*(?:(?!\n## )[\s\S])*)?\n## Install[ \t]*(?=\n)(?:(?!\n## )[\s\S])*\n## Usage[ \t]*(?=\n)(?:(?!\n## )[\s\S])*\n## Configuration[ \t]*(?=\n)(?:(?!\n## )[\s\S])*\n## API[ \t]*(?=\n)(?:(?!\n## )[\s\S])*\n## Contributing[ \t]*(?=\n)(?:(?!\n## )[\s\S])*\n## License[ \t]*(?=\n)(?:(?!\n## )[\s\S])*$'
target: { source: file, path: README.md }
---
