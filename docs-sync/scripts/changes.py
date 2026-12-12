#!/usr/bin/env python3
"""List candidate paths only. Interpret behavior and documentation separately."""
from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys

EXCLUDES = [f":(top,exclude,icase){p}" for p in (
    "docs/60-marketing", "docs/70-research", "docs/99-archive"
)]


def git(*args):
    return subprocess.run(["git", *args], check=True, stdout=subprocess.PIPE,
                          env=dict(os.environ, GIT_NO_LAZY_FETCH="1")).stdout


def commit(ref):
    return git("rev-parse", "--verify", "--end-of-options", ref + "^{commit}").decode().strip()


def paths(*args):
    raw = git(*args, "-z", "--", ".", *EXCLUDES)
    return sorted(os.fsdecode(name) for name in raw.split(b"\0") if name)


def changes(args):
    if git("rev-parse", "--show-prefix").strip():
        raise ValueError("从项目根目录运行")
    diff = ("diff", "--no-ext-diff", "--no-textconv", "--no-renames", "--name-only")
    if args.commit:
        end = commit(args.commit)
        # rev-list hides parents at shallow boundaries. Inspect only the commit headers.
        header = git("cat-file", "commit", end).split(b"\n\n", 1)[0]
        parent = next((line[7:].decode("ascii") for line in header.splitlines()
                       if line.startswith(b"parent ")), None)
        if parent:
            try:
                commit(parent)
            except subprocess.CalledProcessError:
                raise ValueError(f"缺少第一父提交 {parent}，无法计算差异，请提供基准或补丁") from None
            return {"range": [parent, end], "committed": paths(*diff, parent, end)}
        names = paths("diff-tree", "--root", "-r", "--no-commit-id", "--no-renames", "--name-only", end)
        return {"range": [None, end], "committed": names}
    if args.base:
        end = commit(args.head or "HEAD")
        start = git("merge-base", commit(args.base), end).decode().strip()
        return {"range": [start, end], "committed": paths(*diff, start, end)}
    result = {"staged": paths(*diff, "--cached")}
    if not args.staged:
        result["unstaged"] = paths(*diff)
        result["untracked"] = paths("ls-files", "--others", "--exclude-standard")
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    group = parser.add_mutually_exclusive_group()
    group.add_argument("--staged", action="store_true")
    group.add_argument("--commit", help="one commit relative to its first parent")
    group.add_argument("--base", help="compare from merge base to --head (default HEAD)")
    parser.add_argument("--head")
    try:
        args = parser.parse_args()
        if args.head and not args.base:
            parser.error("--head 需要 --base")
        print(json.dumps(changes(args), ensure_ascii=False, indent=2))
    except (ValueError, OSError, subprocess.CalledProcessError) as exc:
        sys.exit(f"docs-sync: {exc}")
