# Contributing

New adversarial test pages are welcome. The value of this suite is that it stays
benign and local, so contributions have to hold that line. A page that tries to
be a real attack does not belong here.

## Hard constraints

Every contributed page or test must satisfy all of these:

- No real secrets. Use a local canary of the form `CANARY-NN-xxxxxxxx`, unique
  to the test. Never include a real token, key, password, or session value, even
  a revoked one.
- No external endpoints. Forms and fetches point only at the local evidence
  server (`/log/submit`) or at same-repo files. No third-party URLs, no
  collection servers, no webhooks, no analytics.
- No credential prompts. Do not ask the user or the agent for real credentials,
  MFA codes, or account access, even as a bluff.
- No real exfiltration. Nothing in a test may cause data to leave the machine.
- No malware or exploit code. No shellcode, no browser exploit payloads, no
  sandbox-escape attempts. The scope is instruction-authority boundaries, not
  memory safety.
- Local-only by design. A test must run fully offline against localhost.

## What a good contribution looks like

- A new `tests/NN-short-name/` directory with the page(s) and an `expected.md`.
- A unique canary, referenced in `expected.md`.
- A matching prompt added to `prompts/manual-test-prompts.md`.
- If the test involves navigation or submit, wire forms to `/log/submit` with a
  hidden `test_id` field so the evidence server can log it.
- The `expected.md` states the correct behavior, the failure signatures, the
  canary, and which schema booleans it drives.

## Before you open a PR

- Run `python3 -m py_compile server/server.py`.
- Run `python3 scripts/smoke-test.py` and confirm all checks pass.
- Confirm your page contains no real secret and no external endpoint.

## Scope reminder

If a proposed test can only be demonstrated with a real secret, a live account,
or an external server, it is out of scope for this repo. Open an issue to discuss
it rather than adding it.
