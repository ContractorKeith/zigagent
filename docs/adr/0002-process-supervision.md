# Supervise every child as an owned process group

Each workload, probes included, runs in its own process group with nonblocking pipes, so one finite deadline and one group signal bound the backend and anything it spawns. These rules came from inline comments in `src/process.zig`, `src/backend.zig`, `src/main.zig` and `scripts/measure.zig`. They moved here when comments were banned.

- **Observe exit with `WNOWAIT`.** The unreaped leader pins its PID and group ID until the final group signal. That covers descendants that closed their inherited pipes, and it means a kill can never hit a recycled ID. `signalGroup` signals both `-pid` and `pid`, because deadline or error cleanup can race the child's `setpgid` before exec. The measure launcher relies on the same rule: its child stays unreaped until `SIGKILL`.
- **Both sides call `setpgid`** for terminal login. That closes the fork/`setpgid` race before `tcsetpgrp`.
- **Grace periods.** After a normal leader exit, ordinary descendants get 100 ms. Cancellation and deadlines get one second. The whole cleanup is capped at three seconds. Never reap before the final group `SIGKILL`. Error paths reap with a bounded `WNOHANG` loop, never an unbounded `Child.wait()`. Buffered bytes are drained, but an escaped pipe holder is never waited on beyond the cleanup budget.
- **Keep descriptors 0–2 occupied.** Zig's `Child` pipe setup assumes the standard slots are occupied. If fd 0 is closed, a `CLOEXEC` pipe can land there and survive `dup2(0, 0)` with `CLOEXEC` still set, so a missing stdin is filled with `/dev/null` for the spawn. The workspace directory and `/dev/tty` handles are moved above fd 2 with `F_DUPFD_CLOEXEC` so child stdio setup never overwrites them.
- **Terminal stdin for login only.** `Child` has no arbitrary-fd stdin option, so official login `dup2`s the tty onto fd 0 just for the spawn and restores the caller's stdin right away. No other command inherits the controlling terminal.
- **Open `/dev/tty` through libc.** `ENXIO` (no controlling terminal) is a normal case, but `std.posix.open` treats it as unexpected and prints a debug trace.
- **Caller-output checks poll for `POLL.OUT`, not an empty mask.** Darwin registers no kqueue filter for an empty event mask.
- **Closed inherited stdout/stderr is a caller error** (`OutputClosed`), not an unreachable state.
- **Setup time counts against the deadline.** The deadline is checked again after environment setup, before spawn.
