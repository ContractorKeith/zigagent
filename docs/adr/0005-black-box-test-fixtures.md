# Black-box tests use disposable, self-expiring fixtures

Tests drive the compiled binary against synthetic fixtures in scratch directories. These rules came from inline comments and docstrings in `tests/`. They moved here when comments were banned.

- **The fake Codex is synthetic only.** It never accesses a model, configuration or credential files. `fake_check.py` descendants always exit on their own within 20 seconds.
- **Never signal recorded child IDs in cleanup.** A recorded backend PID may already have been reaped and reused. Survivors of a failed test expire on their own instead.
- **A zombie counts as stopped.** Orphans can briefly be zombies until the host's init reaps them.
- **One envelope.** `json.loads` on all of stdout rejects concatenated envelopes and any non-JSON chatter, so it doubles as the single-envelope assertion.
- **Parse tests avoid backend startup.** Boundary-value parse tests use a missing `--codex` path, so a one-second timeout never depends on Python fixture startup.
- **Readiness is a handshake, never a sleep.** The fake backend's owned child writes to a pipe after installing its `SIGTERM` handler, and the leader waits on that before reporting `.ready`.
- **Deadline phases are tested deterministically.** The backend-phase timeout is a hanging backend in the failure matrix. The check-handoff phase is covered by Zig unit tests with an already-expired deadline, so no test loops over startup delays.
