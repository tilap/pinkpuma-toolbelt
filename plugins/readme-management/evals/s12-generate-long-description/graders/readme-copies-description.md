---
type: regex
pattern: '^# [^\n]+\n(?:(?!\n## )[\s\S])*?\nCount[ \n]the[ \n]words,[ \n]lines[ \n]and[ \n]characters[ \n]of[ \n]a[ \n]plain[ \n]text[ \n]file[ \n]from[ \n]the[ \n]command[ \n]line[ \n]and[ \n]print[ \n]the[ \n]three[ \n]totals,[ \n]one[ \n]per[ \n]line,[ \n]so[ \n]that[ \n]a[ \n]script[ \n]can[ \n]parse\.\n'
target: { source: file, path: README.md }
---
