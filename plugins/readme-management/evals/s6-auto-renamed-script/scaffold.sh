#!/usr/bin/env bash
# Builds the example project of this case in the empty run workspace.
set -euo pipefail

mkdir -p pages scripts

cat > package.json <<'FIXTURE'
{
  "name": "site-builder",
  "version": "1.0.0",
  "description": "Bundle the pages of a small static site.",
  "license": "MIT",
  "author": "Jane Doe",
  "private": true,
  "scripts": {
    "old": "node scripts/bundle.js",
    "test": "node --test"
  }
}
FIXTURE

cat > scripts/bundle.js <<'FIXTURE'
const { cpSync } = require('node:fs');

cpSync('pages', 'dist', { recursive: true });
FIXTURE

cat > pages/index.html <<'FIXTURE'
<h1>Home</h1>
FIXTURE

cat > README.md <<'FIXTURE'
# site-builder

Bundle the pages of a small static site.

## Install

```sh
npm install
```

## Usage

Bundle the pages into `dist/`:

```sh
npm run old
```

Run the tests:

```sh
npm test
```

## Contributing

Read the [architecture notes](docs/architecture.md) before sending a pull request.

## License

MIT © Jane Doe
FIXTURE

git init -q -b main
git add -A
git -c user.name=fixture -c user.email=fixture@example.com -c commit.gpgsign=false \
  commit -q -m fixture
