---
type: regex
pattern: '^\{\n  "name": "greet-cli",\n  "version": "1\.0\.0",\n  "description": "Greet someone from the command line\.",\n  "license": "MIT",\n  "author": "Jane Doe",\n  "bin": \{\n    "greet-cli": "bin/greet\.js"\n  \},\n  "publishConfig": \{\n    "access": "public"\n  \}\n\}\n$'
target: { source: file, path: package.json }
---
