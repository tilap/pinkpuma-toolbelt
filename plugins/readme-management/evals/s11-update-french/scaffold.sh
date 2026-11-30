#!/usr/bin/env bash
# Builds the example project of this case in the empty run workspace.
set -euo pipefail

mkdir -p bin

cat > package.json <<'FIXTURE'
{
  "name": "horloge",
  "version": "1.0.0",
  "license": "MIT",
  "author": "Jeanne Dupont",
  "bin": {
    "horloge": "bin/horloge.js"
  },
  "engines": {
    "node": ">=18"
  },
  "publishConfig": {
    "access": "public"
  }
}
FIXTURE

cat > bin/horloge.js <<'FIXTURE'
#!/usr/bin/env node
const utc = process.argv.includes('--utc');
const hour12 = process.env.HORLOGE_FORMAT === '12';

console.log(new Date().toLocaleTimeString('fr-FR', { hour12, timeZone: utc ? 'UTC' : undefined }));
FIXTURE

cat > README.md <<'FIXTURE'
# horloge

Affiche l'heure courante dans le terminal.

## Utilisation

Lancez la commande sans argument pour afficher l'heure locale.

```sh
horloge
```

L'option `--utc` affiche l'heure universelle.

## Contribuer

Ouvrez un ticket avant de proposer une modification importante.

## Configuration

La variable `HORLOGE_FORMAT` accepte les valeurs `12` ou `24`.

## Installation

Node.js 18 ou une version plus récente est nécessaire.

```sh
npm install -g horloge
```

## Licence

MIT © Jeanne Dupont
FIXTURE

git init -q -b main
git add -A
git -c user.name=fixture -c user.email=fixture@example.com -c commit.gpgsign=false \
  commit -q -m fixture
