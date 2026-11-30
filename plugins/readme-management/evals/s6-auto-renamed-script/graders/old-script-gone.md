---
type: regex
pattern: '"old"\s*:'
match: not_contains
target: { source: file, path: package.json }
---
