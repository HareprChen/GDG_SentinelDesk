#!/usr/bin/env python3
"""foundation_check.py - did the docs move when the source moved?

Usage:  python3 -I foundation_check.py [--staged | --range A..B | --worktree] [--json]
Exit:   0 = fine (no source changed, or the Foundation docs changed too)
        1 = source files changed and nothing under docs_dir did
        2 = could not run (not a git repo, bad range)

Reads <repo>/.pdlc/config.json: docs_dir, source_globs, ignore_globs (defaults below).
A file counts as source when it matches a source glob and no ignore glob, and is not under
docs_dir. Default mode is --worktree (staged + unstaged + untracked, against HEAD).
This file is self-contained: init_project.sh copies it to .pdlc/bin/ for the git hook.
Python 3 standard library only.
"""
import json
import os
import re
import subprocess
import sys

DEFAULTS = {
    "docs_dir": "docs/foundation",
    "source_globs": ["**/*"],
    "ignore_globs": ["docs/**", "*.md", ".pdlc/**", ".claude/**"],
}


def git(args, cwd):
    r = subprocess.run(["git"] + args, cwd=cwd, capture_output=True, text=True)
    return r.returncode, r.stdout, r.stderr


def glob_re(pat):
    """gitignore-flavoured glob -> regex. A pattern without '/' matches at any depth."""
    pat = pat.lstrip("/")
    i, out = 0, ""
    while i < len(pat):
        c = pat[i]
        if pat.startswith("**/", i):
            out += "(?:.*/)?"
            i += 3
        elif pat.startswith("**", i):
            out += ".*"
            i += 2
        elif c == "*":
            out += "[^/]*"
            i += 1
        elif c == "?":
            out += "[^/]"
            i += 1
        else:
            out += re.escape(c)
            i += 1
    if "/" not in pat:
        out = "(?:.*/)?" + out
    return re.compile("^" + out + "$")


def matches(path, globs):
    return any(glob_re(g).match(path) for g in globs)


def load_config(top):
    cfg = dict(DEFAULTS)
    p = os.path.join(top, ".pdlc", "config.json")
    try:
        with open(p, encoding="utf-8") as f:
            cfg.update({k: v for k, v in json.load(f).items() if k in DEFAULTS})
    except FileNotFoundError:
        pass
    except (ValueError, OSError):
        print("Note: .pdlc/config.json could not be read; using defaults.", file=sys.stderr)
    return cfg


def split_z(s):
    return [x for x in s.split("\0") if x]


def changed_files(mode, arg, top):
    if mode == "staged":
        rc, out, err = git(["diff", "--cached", "--name-only", "-z", "--no-renames"], top)
    elif mode == "range":
        a, sep, b = arg.partition("..")
        if not sep or not a or not b:
            return None, "The range must look like A..B."
        rc, out, err = git(["diff", "--name-only", "-z", "--no-renames", a, b], top)
    else:
        rc, out, err = git(["rev-parse", "--verify", "-q", "HEAD"], top)
        if rc == 0:
            rc, out, err = git(["diff", "HEAD", "--name-only", "-z", "--no-renames"], top)
        else:
            rc, out, err = git(["diff", "--cached", "--name-only", "-z", "--no-renames"], top)
        if rc == 0:
            rc2, out2, _ = git(["ls-files", "--others", "--exclude-standard", "-z"], top)
            out = out + "\0" + (out2 if rc2 == 0 else "")
    if rc != 0:
        return None, err.strip() or "git failed"
    return sorted(set(split_z(out))), None


def classify(files, cfg):
    docs = cfg["docs_dir"].strip("/") + "/"
    docs_changed, source = [], []
    for f in files:
        if f.startswith(docs):
            docs_changed.append(f)
        elif matches(f, cfg["source_globs"]) and not matches(f, cfg["ignore_globs"]):
            source.append(f)
    return source, docs_changed


def main(argv):
    mode, arg, as_json = "worktree", None, False
    i = 0
    while i < len(argv):
        a = argv[i]
        if a == "--staged":
            mode = "staged"
        elif a == "--worktree":
            mode = "worktree"
        elif a == "--range" and i + 1 < len(argv):
            mode, arg = "range", argv[i + 1]
            i += 1
        elif a.startswith("--range="):
            mode, arg = "range", a.split("=", 1)[1]
        elif a == "--json":
            as_json = True
        else:
            print(__doc__.split("Exit:")[0], file=sys.stderr)
            return 2
        i += 1
    rc, out, _ = git(["rev-parse", "--show-toplevel"], os.getcwd())
    if rc != 0:
        print("This folder is not a git repository, so there is nothing to check.", file=sys.stderr)
        return 2
    top = out.strip()
    cfg = load_config(top)
    files, err = changed_files(mode, arg, top)
    if files is None:
        print(f"Could not read the changes: {err}", file=sys.stderr)
        return 2
    source, docs_changed = classify(files, cfg)
    ok = not source or bool(docs_changed)
    if as_json:
        print(json.dumps({"ok": ok, "source_changed": source, "docs_changed": docs_changed,
                          "docs_dir": cfg["docs_dir"]}, indent=2))
    elif not ok:
        print(f"Source files changed, but nothing under {cfg['docs_dir']}/ did:")
        for f in source[:30]:
            print(f"  {f}")
        if len(source) > 30:
            print(f"  ... and {len(source) - 30} more")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
