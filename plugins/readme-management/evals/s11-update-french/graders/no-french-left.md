---
type: regex
pattern: 'l[''’]heure|\b(?:Affiche|Lancez|Ouvrez|La variable|accepte les|n[ée]cessaire)'
flags: i
match: not_contains
target: { source: file, path: README.md }
---
