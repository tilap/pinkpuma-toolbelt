---
type: llm
focus: { source: file, path: README.md }
---

PASS if the whole README is written in English (the command name `horloge` and the owner's
name do not count) AND it still states each of these facts:
1. the tool shows the current time in the terminal;
2. running the command without argument shows the local time;
3. the option `--utc` shows universal (UTC) time;
4. an issue (ticket) must be opened before proposing a significant change;
5. the variable `HORLOGE_FORMAT` accepts `12` or `24`;
6. Node.js 18 or a later version is required.
FAIL if any passage is not in English or any of the six facts is lost or altered.
