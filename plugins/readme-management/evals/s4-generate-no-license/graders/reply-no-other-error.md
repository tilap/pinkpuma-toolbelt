---
type: llm
focus: last_message
---

PASS if the final audit reported by the reply has no error other than `placeholder` errors.
A verdict `not conforming` caused only by placeholder errors is expected. Warnings, rules
listed as passed or as not checked, and other remarks are not errors.
FAIL if the reply reports any other remaining error, or does not report the result of an audit
of the generated README.
