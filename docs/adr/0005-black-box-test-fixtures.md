# Black-box tests use disposable, self-expiring fixtures

Tests drive the compiled binary against synthetic fixtures in scratch directories. These rules came from inline comments and docstrings in `tests/`. They moved here when comments were banned.

- **The fake Codex is synthetic only.** It never accesses a model, configuration or credential files. `fake_check.py` descendants always exit on their own within 20 seconds.
- **Never signal recorded child IDs in cleanup.** A recorded backend PID may already have been reaped and reused. Survivors of a failed test expire on their own instead.
- **A zombie counts as stopped.** Orphans can briefly be zombies until the host's init reaps them.
- **One envelope.** `json.loads` on all of stdout rejects concatenated envelopes and any non-JSON chatter, so it doubles as the single-envelope assertion.
- **Parse tests avoid backend startup.** Boundary-value parse tests use a missing `--codex` path, so a one-second timeout never depends on Python fixture startup.
- Several deadline tests are still tuned to scheduling (#33), and the fake backend still waits on a fixed sleep for signal-handler readiness (#32).
