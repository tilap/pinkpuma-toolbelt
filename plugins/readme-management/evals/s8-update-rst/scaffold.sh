#!/usr/bin/env bash
# Builds the example project of this case in the empty run workspace.
set -euo pipefail

mkdir -p bin

cat > package.json <<'FIXTURE'
{
  "name": "greet-cli",
  "version": "1.0.0",
  "description": "Greet someone from the command line.",
  "license": "MIT",
  "author": "Jane Doe",
  "bin": {
    "greet-cli": "bin/greet.js"
  },
  "publishConfig": {
    "access": "public"
  }
}
FIXTURE

cat > bin/greet.js <<'FIXTURE'
#!/usr/bin/env node
const name = process.argv[2];
if (!name) {
  console.log('Usage: greet-cli <name>');
  process.exit(1);
}
console.log(`Hello, ${name}!`);
FIXTURE

cat > README.rst <<'FIXTURE'
greet-cli
=========

Greet someone from the command line.

Usage
-----

::

    greet-cli Ada
FIXTURE

git init -q -b main
git add -A
git -c user.name=fixture -c user.email=fixture@example.com -c commit.gpgsign=false \
  commit -q -m fixture
