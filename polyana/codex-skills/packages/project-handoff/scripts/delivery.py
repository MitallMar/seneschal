"""Read-only, path-specific Git comparison. Only named remotes are queried."""

import argparse
import json
import os
import subprocess
from pathlib import Path


def git(*args):
    p = subprocess.run(
        ["git", "--literal-pathspecs", *args],
        check=False,
        capture_output=True,
        encoding="utf-8",
        errors="replace",
        timeout=25,
        env={
            **os.environ,
            "GIT_TERMINAL_PROMPT": "0",
            "GIT_OPTIONAL_LOCKS": "0",
            "GIT_NO_LAZY_FETCH": "1",
        },
    )
    if p.returncode:
        raise RuntimeError("git " + args[0] + " failed")
    return p.stdout.rstrip("\n")


def entry(commit, path):
    row = git("ls-tree", "-z", commit, "--", path)
    if not row:
        return None
    if row.count("\0") != 1:
        raise ValueError("Expected one file")
    mode, kind, oid = row.split("\t", 1)[0].split()
    if kind != "blob":
        raise ValueError("Use individual files, not folders or submodules")
    return [mode, oid]


def inspect(paths, remote=None, branch=None):
    if git("rev-parse", "--show-prefix"):
        raise ValueError("Run from the root of the worktree")
    head = git("rev-parse", "--verify", "HEAD")
    result = {
        "head": head,
        "local_branch": git("branch", "--show-current"),
        "remote": remote,
        "branch": branch,
        "remote_head": None,
        "lookup": "not_requested",
        "files": {},
    }
    if bool(remote) != bool(branch):
        raise ValueError("Specify both --branch and --remote")
    if remote:
        if remote.startswith("-") or remote not in git("remote").splitlines():
            raise ValueError("Expected a configured remote name")
        ref = "refs/heads/" + branch
        git("check-ref-format", ref)
        try:
            rows = git("ls-remote", "--heads", remote, ref).splitlines()
            oid = next((x.split("\t")[0] for x in rows if x.endswith("\t" + ref)), None)
            result["remote_head"] = oid
            result["lookup"] = "confirmed" if oid else "branch_missing"
        except (RuntimeError, subprocess.TimeoutExpired):
            result["lookup"] = "unavailable"
    for p in paths:
        path = Path(p)
        if path.anchor or ".." in path.parts or path.is_dir() or not path.parts:
            raise ValueError("Expected a repository-relative file")
        name = path.as_posix()
        status = git(
            "status", "--porcelain=v1", "--untracked-files=all", "--ignored", "--", name
        )
        local = entry(head, name)
        item = {
            "status": status[:2] or ("clean" if local else "absent"),
            "head_entry": local,
            "remote_entry": None,
            "comparison": "unknown",
        }
        if result["remote_head"]:
            try:
                other = entry(result["remote_head"], name)
                item["remote_entry"] = other
                item["comparison"] = (
                    "missing_remote"
                    if not other
                    else "missing_local_commit"
                    if not local
                    else "different"
                    if local != other
                    else "same_commit_content_dirty_workspace"
                    if status
                    else "same_content"
                )
            except (RuntimeError, subprocess.TimeoutExpired):
                item["comparison"] = "unknown"
        result["files"][name] = item
    return result


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("paths", nargs="+")
    cli.add_argument("--remote")
    cli.add_argument("--branch")
    print(json.dumps(inspect(**vars(cli.parse_args())), ensure_ascii=False, indent=2))
