---
type: regex
pattern: '\b(?:MIT|Apache|GPL|LGPL|AGPL|BSD|ISC|MPL|UNLICENSED|Unlicense)\b'
match: not_contains
target: { source: file, path: README.md }
---
