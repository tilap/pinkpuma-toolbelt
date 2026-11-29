---
type: regex
pattern: '^\{\n  "name": "wordtally",\n  "version": "1\.0\.0",\n  "description": "Count the words of a text file from the command line\.",\n  "bin": \{\n    "wordtally": "bin/wordtally\.js"\n  \},\n  "publishConfig": \{\n    "access": "public"\n  \}\n\}\n$'
target: { source: file, path: package.json }
---
