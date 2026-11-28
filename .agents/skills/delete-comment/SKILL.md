---
name: delete-comment
description: Sweep zigagent for code comments and docstrings, sort each one into tautology, stale, excuse or decision record, then delete it, file an issue for the hack it hid, or move it into an ADR, and lower the comment ratchet. Use for "/delete-comment", "clean up comments", or when scripts/lint-comments.py reports comments left to remove.
---

# delete-comment — zigagent

Comments are banned in tracked `.zig`, `.py` and `.sh` files, and that includes Python docstrings. `scripts/lint-comments.py` enforces a ratchet through `scripts/comment-baseline.json`: a file may never gain comments, and the baseline must be lowered as soon as comments are removed. Version tags beside pinned action SHAs in `.github/workflows/*.yml` are the one allowed kind of comment. They are outside the lint.

## 1. Inventory

```bash
python3 scripts/lint-comments.py --report
```

Read each comment together with the code around it, not on its own line.

## 2. Classify each comment

| Kind | Test | Action |
|---|---|---|
| Tautology | Repeats what the code, a name or a test name already says. | Delete. |
| Stale | Names code, milestones, numbers or behavior that no longer exist. Check against the current source and docs. | Delete. |
| Excuse | Explains why a hack is acceptable: a magic sleep, duplicated tables, a buffer swapped after init, timing-tuned tests. The comment is what lets the hack get copied. | Delete, and file one issue per hack. |
| Decision record | A non-obvious why: OS quirks, races, contract rules, security or reproducibility constraints. | Move into an ADR, then delete. |

If a comment fits both excuse and decision record, file the issue and also record the constraint in the ADR.

## 3. Act

- **Issues:** `gh issue create --label enhancement`, titled `<type>: <fix>`. Quote the deleted comment with its `path:line`, then give the hack, the fix and a "Done when" check. Group comments that hide the same hack into one issue.
- **ADRs:** add to the themed ADR in `docs/adr/` when one fits: 0002 process supervision, 0003 backend contract, 0004 build/release tooling, 0005 test fixtures. Otherwise create the next number, using the existing style: a `#` title, one framing paragraph, then decision bullets. Name the source file and keep the why. Reference the issue numbers of related excuses.
- **Delete:** remove the whole line for full-line comments, and only the comment for trailing ones. A function left with an empty body after its docstring goes needs `pass` or a real statement.

## 4. Ratchet and gate

```bash
python3 scripts/lint-comments.py --update   # lowers counts; refuses to raise them
bash scripts/accept.sh                      # includes the lint; Zig 0.15.2 on PATH
```

Commit the source, the ADRs and the lowered baseline together as `chore: delete comments ...`. Include the counts before and after in the PR body. Never raise the baseline to make the lint pass: move the decision to an ADR instead.
