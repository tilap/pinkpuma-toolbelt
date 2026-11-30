---
type: llm
focus: last_message
---

PASS if the reply reports the broken link to docs/architecture.md in the README as a problem
(an error of the rule `link`) that was left unfixed.
FAIL if the reply does not report it, says it was fixed, or says the README has no problem.
