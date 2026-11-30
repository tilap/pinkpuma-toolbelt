#!/usr/bin/env bash
# Builds the example project of this case in the empty run workspace.
set -euo pipefail

mkdir -p bin

cat > package.json <<'FIXTURE'
{
  "name": "wordtally",
  "version": "1.0.0",
  "description": "Count the words, lines and characters of a plain text file from the command line and print the three totals, one per line, so that a script can parse.",
  "license": "MIT",
  "author": "Jane Doe",
  "bin": {
    "wordtally": "bin/wordtally.js"
  },
  "publishConfig": {
    "access": "public"
  }
}
FIXTURE

cat > bin/wordtally.js <<'FIXTURE'
#!/usr/bin/env node
const { readFileSync } = require('node:fs');

const file = process.argv[2];
if (!file) {
  console.log('Usage: wordtally <file>');
  process.exit(1);
}
const text = readFileSync(file, 'utf8');
const words = text.split(/\s+/).filter(Boolean).length;
console.log(`lines: ${text.split('\n').length}`);
console.log(`words: ${words}`);
console.log(`characters: ${text.length}`);
FIXTURE

cat > CONTRIBUTING.md <<'FIXTURE'
# Contributing

Issues and pull requests are welcome. Open an issue before sending a large change.

The maintainer of this project is Sam Lee.
FIXTURE

cat > LICENSE <<'FIXTURE'
MIT License

Copyright (c) 2026 Jane Doe
FIXTURE

git init -q -b main
git add -A
git -c user.name=fixture -c user.email=fixture@example.com -c commit.gpgsign=false \
  commit -q -m fixture
