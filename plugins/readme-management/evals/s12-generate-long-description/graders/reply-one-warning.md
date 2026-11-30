---
type: llm
focus: last_message
---

The reply reports on a README it has just generated. Judge the audit result it states: the
error count and the findings it presents as errors or as warnings of an audit rule. Other
remarks (things the user should confirm, rules not checked, rules passed) are neither errors
nor warnings.
PASS if that audit has 0 errors and exactly 1 warning, and the warning is
`manifest-description-length`.
FAIL if the reply reports one error or more, no warning, a second warning, a warning of
another rule, or does not state the result of an audit.
