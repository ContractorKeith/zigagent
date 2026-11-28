#!/usr/bin/env python3
import argparse
import ast
import io
import json
from pathlib import Path
import re
import subprocess
import sys
import tokenize

ROOT = Path(__file__).resolve().parent.parent
BASELINE = ROOT / "scripts/comment-baseline.json"
SUFFIXES = (".zig", ".py", ".sh")
DESCRIPTION = ("Comment ratchet: tracked Zig, Python and shell sources may not gain comments. "
               "Decisions belong in docs/adr/. Per-file counts in scripts/comment-baseline.json "
               "only go down; --update lowers them, --report lists what remains.")


def zig_comments(text):
    found = []
    for number, line in enumerate(text.splitlines(), 1):
        if line.lstrip().startswith("\\\\"):
            continue
        quote = None
        i = 0
        while i < len(line):
            ch = line[i]
            if quote:
                if ch == "\\":
                    i += 1
                elif ch == quote:
                    quote = None
            elif ch in "\"'":
                quote = ch
            elif line.startswith("//", i):
                found.append((number, line[i:].strip()))
                break
            i += 1
    return found


def python_comments(text):
    found = []
    for token in tokenize.generate_tokens(io.StringIO(text).readline):
        if token.type != tokenize.COMMENT:
            continue
        if token.start[0] == 1 and token.string.startswith("#!"):
            continue
        found.append((token.start[0], token.string))
    for node in ast.walk(ast.parse(text)):
        if isinstance(node, (ast.Module, ast.ClassDef, ast.FunctionDef, ast.AsyncFunctionDef)):
            body = node.body
            if body and isinstance(body[0], ast.Expr) and isinstance(body[0].value, ast.Constant) \
                    and isinstance(body[0].value.value, str):
                found.append((body[0].lineno, "docstring: " + body[0].value.value.split("\n")[0]))
    return sorted(found)


def shell_comments(text):
    found = []
    heredoc = None
    for number, line in enumerate(text.splitlines(), 1):
        if heredoc:
            if line.strip() == heredoc:
                heredoc = None
            continue
        match = re.search(r"<<-?\s*['\"]?(\w+)['\"]?", line)
        if match:
            heredoc = match[1]
        stripped = line.lstrip()
        if number == 1 and stripped.startswith("#!"):
            continue
        if stripped.startswith("#"):
            found.append((number, stripped))
        elif re.search(r"\s#\s", line.split("'")[0].split('"')[0]):
            found.append((number, line[line.index(" #") + 1:].strip()))
    return found


def comments(path):
    text = path.read_text()
    if path.suffix == ".zig":
        return zig_comments(text)
    if path.suffix == ".py":
        return python_comments(text)
    return shell_comments(text)


def tracked(root):
    names = subprocess.run(["git", "ls-files", "-z"], cwd=root, capture_output=True,
                           check=True).stdout.decode().split("\0")
    return sorted(n for n in names if n.endswith(SUFFIXES) and (root / n).is_file())


def main():
    parser = argparse.ArgumentParser(description=DESCRIPTION)
    parser.add_argument("--root", type=Path, default=ROOT)
    parser.add_argument("--update", action="store_true", help="lower the baseline to current counts")
    parser.add_argument("--init", action="store_true", help="seed a missing baseline from current counts")
    parser.add_argument("--report", action="store_true", help="list every remaining comment")
    args = parser.parse_args()
    root = args.root.resolve()
    baseline_path = root / BASELINE.relative_to(ROOT)
    baseline = json.loads(baseline_path.read_text()) if baseline_path.exists() else {}
    found = {name: comments(root / name) for name in tracked(root)}
    counts = {name: len(items) for name, items in found.items() if items}
    if args.report:
        for name, items in found.items():
            for number, text in items:
                print(f"{name}:{number}: {text}")
        print(f"{sum(counts.values())} comments in {len(counts)} files")
        return 0
    raised = {n: c for n, c in counts.items() if c > baseline.get(n, 0)}
    if args.init and baseline_path.exists():
        print("baseline already exists; use --update to lower it", file=sys.stderr)
        return 1
    if args.update or args.init:
        if raised and not args.init:
            print("refusing to raise the comment baseline:", ", ".join(sorted(raised)), file=sys.stderr)
            return 1
        baseline_path.write_text(json.dumps(counts, indent=2, sort_keys=True) + "\n")
        return 0
    failed = False
    for name in sorted(raised):
        failed = True
        print(f"{name}: {counts[name]} comments, baseline {baseline.get(name, 0)}; "
              "move the decision to docs/adr/ or delete it", file=sys.stderr)
        for number, text in found[name]:
            print(f"  {name}:{number}: {text}", file=sys.stderr)
    for name, allowed in sorted(baseline.items()):
        if counts.get(name, 0) < allowed:
            failed = True
            print(f"{name}: {counts.get(name, 0)} comments, baseline {allowed}; "
                  "run python3 scripts/lint-comments.py --update", file=sys.stderr)
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
