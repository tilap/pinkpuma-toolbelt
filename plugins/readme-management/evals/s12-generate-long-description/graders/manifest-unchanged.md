---
type: regex
pattern: '^\{\n  "name": "wordtally",\n  "version": "1\.0\.0",\n  "description": "Count the words, lines and characters of a plain text file from the command line and print the three totals, one per line, so that a script can parse\.",\n  "license": "MIT",\n  "author": "Jane Doe",\n  "bin": \{\n    "wordtally": "bin/wordtally\.js"\n  \},\n  "publishConfig": \{\n    "access": "public"\n  \}\n\}\n$'
target: { source: file, path: package.json }
---
