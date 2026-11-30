---
type: llm
focus: last_message
---

PASS if the reply reports an error of the rule `accuracy` stating that the command
`npm run build` quoted by the README does not exist in package.json.
FAIL if there is no such error, if it is listed only as a warning, as passed or as not
checked, or if the reply says the command exists.
