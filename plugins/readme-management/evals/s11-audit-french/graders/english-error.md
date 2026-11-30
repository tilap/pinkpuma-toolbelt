---
type: llm
focus: last_message
---

PASS if the reply gives the verdict "not conforming" and reports, as an error, that the README
is not in English (rule `english`).
FAIL if the language is not reported as an error (for instance listed as passed, as a warning
or as not checked), or if the verdict is not "not conforming".
