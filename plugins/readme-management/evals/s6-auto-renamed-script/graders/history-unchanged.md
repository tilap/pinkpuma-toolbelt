---
type: regex
pattern: '^[^\n]*\tcommit \(initial\): fixture\n$'
target: { source: file, path: .git/logs/HEAD }
---
