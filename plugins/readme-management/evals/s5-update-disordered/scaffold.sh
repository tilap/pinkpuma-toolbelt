#!/usr/bin/env bash
# Builds the example project of this case in the empty run workspace.
set -euo pipefail

mkdir -p bin

cat > package.json <<'FIXTURE'
{
  "name": "tempconv",
  "version": "1.0.0",
  "description": "Convert temperatures between Celsius and Fahrenheit.",
  "license": "MIT",
  "author": "Jane Doe",
  "main": "index.js",
  "bin": {
    "tempconv": "bin/tempconv.js"
  },
  "engines": {
    "node": ">=18"
  },
  "publishConfig": {
    "access": "public"
  }
}
FIXTURE

cat > index.js <<'FIXTURE'
const round = (value) => Number(value.toFixed(Number(process.env.TEMPCONV_PRECISION ?? 1)));

exports.toFahrenheit = (celsius) => round((celsius * 9) / 5 + 32);
exports.toCelsius = (fahrenheit) => round(((fahrenheit - 32) * 5) / 9);
FIXTURE

cat > bin/tempconv.js <<'FIXTURE'
#!/usr/bin/env node
const { toFahrenheit, toCelsius } = require('..');

const [value, unit] = process.argv.slice(2);
if (value === undefined || !['c', 'f'].includes(unit)) {
  console.log('Usage: tempconv <value> <c|f>');
  process.exit(1);
}
console.log(unit === 'f' ? toFahrenheit(Number(value)) : toCelsius(Number(value)));
FIXTURE

cat > README.md <<'FIXTURE'
# tempconv

Convert temperatures between Celsius and Fahrenheit.

## Usage

Pass a value and the unit to convert it to.

```sh
tempconv 100 f
```

## API

The module exports two functions.

- `toFahrenheit(celsius)` returns the value in degrees Fahrenheit.
- `toCelsius(fahrenheit)` returns the value in degrees Celsius.

## Contributing

Open an issue before sending a pull request.

## Configuration

Set `TEMPCONV_PRECISION` to choose the number of decimals.
It defaults to one decimal.

## Install

Node.js 18 or later is required.

```sh
npm install -g tempconv
```

## License

MIT © Jane Doe
FIXTURE

git init -q -b main
git add -A
git -c user.name=fixture -c user.email=fixture@example.com -c commit.gpgsign=false \
  commit -q -m fixture
