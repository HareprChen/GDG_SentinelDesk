#!/usr/bin/env python3
"""check_bypass.py - find commits that reached the remote without the pre-push check.

Usage:  python3 -I check_bypass.py [--upstream REF] [--baseline SHA] [--since REF] [--json] [--record]
Exit:   0 = no UNCLEARED bypass since the last signed release (or since setup, first release)
        1 = at least one uncleared bypass in that window: a pushed commit with no verified hook
            run AND source changes without a Foundation doc change, not cleared (see below)
        2 = could not run

Release-checklist item 3 is: no uncleared bypass of the Foundation hook since the last signed
release (or since setup, for the first release). Every bypass stays listed in the record
permanently: the "Hook bypasses" table in PDLC_STATE.md is never edited down.

Clearance (owner-approved policy, 2026-11-05). A bypassed commit C is CLEARED only when all hold:
  1. Docs brought up to date: a remediation commit R, after C, reachable from HEAD, changed a
     file under <docs_dir>/systems/ with a real (non-whitespace) diff, judged by `git diff -w --ignore-blank-lines`.
     A whitespace-only or comment-spacing edit does not count. That file's `Last reviewed`
     date, as of R, is on or after the date of C.
  2. Owner sign-off: docs/decisions.md, read from HEAD (a committed row; the working tree is
     ignored, so an uncommitted sign-off clears nothing), has a row whose decision names C
     (a sha prefix of at least 7 characters, or a range A..B that contains C, A included), the
     word "bypass", a reason, "remediation <sha>" (that is R), and the doc path(s) it fixed
     (each under <docs_dir>/systems/); and whose decided-by cell is the owner named in
     .pdlc/config.json (else PDLC_STATE.md; read from HEAD first). Agents never write this
     signature: the Scribe records it only when the owner gives it.
  3. Every doc path the row names changed in R (non-whitespace diff) and has `Last reviewed` on
     or after C's date.
The script cannot tell who typed the owner's name, and it cannot tell whether the doc says
the right thing, so a verifier and the human reading the row stay part of the check.
An uncleared bypass fails item 3. A cleared one passes item 3 but is still listed, as a
tension recorded in the release record.

How it works: take every commit reachable from the upstream (default: the branch's upstream,
else origin/<current branch>, else origin/HEAD). Each .pdlc/hook-log line is
`<iso-date> <remote> <local-sha> <remote-sha>`; the commits that push brought are
`<remote-sha>..<local-sha>` (all of local-sha when remote-sha is all zeros). The hook-log is
per machine and is not committed, so on a fresh clone it is empty. For that reason a commit
that is not in the log is not called a bypass at once. Its own diff is checked again with the
Foundation check:
  - unlogged but compliant: its source changes came with a Foundation doc change (or it
    changed no source). Informational only.
  - unlogged and missing docs: source changed and no doc did. That is a bypass.
Commits at or before the one that first added .pdlc/config.json are ignored (history that
predates the project's setup); --baseline overrides that.

--since REF sets where the item-3 window starts (commits after REF count). Default: the latest
row of the "Releases" table in PDLC_STATE.md (Date | Commit | Signed-by; the commit may be a
tag), else the baseline. Bypasses before that point are still listed, as "earlier", and
never stop being part of the record.

Config watch: it also warns when .pdlc/config.json differs from its content at the window's
start (the release commit, else the baseline). Editing source_globs, ignore_globs or
docs_dir can switch the Foundation check off without any bypass, so those changes are shown.
Warnings do not change the exit code; the owner reads them before signing item 3.

--record also prints a row ready to paste under "Hook bypasses" in PDLC_STATE.md. It never
edits files. Python 3 standard library only.
"""
import json
import os
import re
import subprocess
import sys

EMPTY_TREE = "4b825dc642cb6eb9a060e54bf8d69288fbee4904"
CRITICAL_KEYS = ("source_globs", "ignore_globs", "docs_dir", "owner")


def git(args, cwd):
    r = subprocess.run(["git"] + args, cwd=cwd, capture_output=True, text=True)
    return r.returncode, r.stdout.strip()


def pick_upstream(top, given):
    if given:
        return given
    rc, out = git(["rev-parse", "--abbrev-ref", "--symbolic-full-name", "@{u}"], top)
    if rc == 0 and out:
        return out
    rc, branch = git(["rev-parse", "--abbrev-ref", "HEAD"], top)
    cands = ["origin/" + branch] if rc == 0 else []
    for cand in cands + ["origin/HEAD"]:
        if git(["rev-parse", "--verify", "-q", cand], top)[0] == 0:
            return cand
    return None


def load_foundation_check():
    """Import the sibling foundation_check.py (plugin/scripts or .pdlc/bin hold both)."""
    here = os.path.dirname(os.path.abspath(__file__))
    sys.path.insert(0, here)
    try:
        import foundation_check
        return foundation_check
    except Exception:
        return None
    finally:
        sys.path.pop(0)


def latest_release(top):
    """The last data row of '## Releases' in PDLC_STATE.md -> (date, commit, signer) or None."""
    p = os.path.join(top, "PDLC_STATE.md")
    try:
        with open(p, encoding="utf-8") as f:
            lines = f.read().splitlines()
    except OSError:
        return None
    last, inside = None, False
    for line in lines:
        if line.startswith("## "):
            inside = line[3:].strip().lower() == "releases"
            continue
        if inside and line.startswith("|"):
            c = [x.strip() for x in line.strip().strip("|").split("|")] + ["", "", ""]
            if c[0] and c[0].lower() != "date" and not set(c[0]) <= {"-", ":"} and c[1]:
                last = (c[0], c[1], c[2])
    return last


def commit_compliant(fc, top, sha, cfg):
    """Re-run the Foundation check on one commit's own diff. True = compliant."""
    rc, parent = git(["rev-parse", "--verify", "-q", sha + "^"], top)
    base = parent if rc == 0 and parent else EMPTY_TREE
    files, err = fc.changed_files("range", base + ".." + sha, top)
    if files is None:
        return False
    source, docs = fc.classify(files, cfg)
    return not source or bool(docs)


def config_changes(top, ref):
    """List differences between .pdlc/config.json at ref and in the working tree."""
    out = []
    path = os.path.join(top, ".pdlc", "config.json")
    try:
        with open(path, encoding="utf-8") as f:
            now = json.load(f)
    except FileNotFoundError:
        return [{"key": "(file)", "was": "present", "now": "MISSING", "critical": True}]
    except (ValueError, OSError):
        return [{"key": "(file)", "was": "valid JSON", "now": "unreadable", "critical": True}]
    rc, text = git(["show", ref + ":.pdlc/config.json"], top)
    if rc != 0:
        return []
    try:
        was = json.loads(text)
    except ValueError:
        return []
    for k in sorted(set(was) | set(now)):
        if was.get(k) != now.get(k):
            out.append({"key": k, "was": was.get(k), "now": now.get(k), "critical": k in CRITICAL_KEYS})
    return out


def head_text(top, path):
    """A file's content as committed at HEAD, or None."""
    rc, _ = git(["cat-file", "-e", "HEAD:" + path], top)
    if rc != 0:
        return None
    r = subprocess.run(["git", "show", "HEAD:" + path], cwd=top, capture_output=True)
    return r.stdout.decode("utf-8", errors="replace") if r.returncode == 0 else None


def work_text(top, path):
    try:
        with open(os.path.join(top, path), encoding="utf-8") as f:
            return f.read()
    except OSError:
        return None


def owner_name(top):
    """The owner named in .pdlc/config.json, else PDLC_STATE.md front matter; '' if unset.
    The committed (HEAD) copies are read first, then the working tree."""
    bad = ("", "<owner>", "<name>", "owner")
    for reader in (head_text, work_text):
        text = reader(top, ".pdlc/config.json")
        if text:
            try:
                o = str(json.loads(text).get("owner", "")).strip()
                if o.lower() not in bad and not o.startswith("<"):
                    return o
            except ValueError:
                pass
        text = reader(top, "PDLC_STATE.md")
        if text:
            for line in text.splitlines()[:20]:
                if line.startswith("owner:"):
                    o = line.split(":", 1)[1].strip()
                    if o.lower() not in bad and not o.startswith("<"):
                        return o
    return ""


def decisions_rows(top):
    """Rows of docs/decisions.md as committed at HEAD, as lists of cells (header and separator
    rows dropped). The working tree is not read: a sign-off counts only once committed."""
    text = head_text(top, "docs/decisions.md")
    lines = text.splitlines() if text else []
    rows = []
    for line in lines:
        if not line.startswith("|"):
            continue
        c = [x.strip() for x in line.strip().strip("|").split("|")]
        if not c or set(c[0]) <= {"-", ":", " "} or c[0].lower() == "date":
            continue
        rows.append(c)
    return rows


def is_ancestor(top, a, b):
    return git(["merge-base", "--is-ancestor", a, b], top)[0] == 0


def resolve(top, ref):
    rc, out = git(["rev-parse", "--verify", "-q", ref + "^{commit}"], top)
    return out if rc == 0 and out else None


def docs_changed_in(fc, top, cfg, base, tip):
    files, _ = fc.changed_files("range", base + ".." + tip, top)
    if files is None:
        return False
    _, docs = fc.classify(files, cfg)
    return bool(docs)


def commit_date(top, sha):
    return git(["log", "-1", "--format=%cd", "--date=short", sha], top)[1]


def real_doc_changes(top, cfg, rem):
    """Files under <docs_dir>/systems/ that R changed with a non-whitespace diff (git diff -w)."""
    prefix = str(cfg.get("docs_dir", "docs/foundation")).strip("/") + "/systems/"
    rc, out = git(["diff", "-w", "--ignore-blank-lines", "--numstat", "--no-renames", rem + "^", rem, "--", prefix], top)
    if rc != 0:
        return set()
    changed = set()
    for line in out.splitlines():
        parts = line.split("\t", 2)
        if len(parts) == 3 and parts[2].startswith(prefix) and not os.path.basename(parts[2]).startswith("_"):
            if parts[0] == "-" or int(parts[0]) + int(parts[1]) > 0:
                changed.add(parts[2])
    return changed


def last_reviewed(top, rem, path):
    rc, _ = git(["cat-file", "-e", rem + ":" + path], top)
    if rc != 0:
        return ""
    r = subprocess.run(["git", "show", rem + ":" + path], cwd=top, capture_output=True)
    m = re.search(r"Last reviewed\W*(\d{4}-\d{2}-\d{2})", r.stdout.decode("utf-8", errors="replace"), re.I)
    return m.group(1) if m else ""


def clearance(fc, top, cfg, sha, owner, rows):
    """-> (cleared, why, info). info has remediation, row_date, owner, docs when cleared."""
    if fc is None:
        return False, "the Foundation check could not be loaded", None
    if not docs_changed_in(fc, top, cfg, sha, "HEAD"):
        return False, "docs are not up to date: no change under the docs folder after this commit", None
    if not owner:
        return False, "no owner is named in .pdlc/config.json or PDLC_STATE.md, so no sign-off can match", None
    docs_dir = str(cfg.get("docs_dir", "docs/foundation")).strip("/")
    when = commit_date(top, sha)
    why = "docs are current, but no owner-signed row in docs/decisions.md (committed at HEAD) accepts this bypass"
    for c in rows:
        c = c + [""] * 5
        text = " ".join(c[:3])
        if "bypass" not in text.lower() or "reason" not in text.lower():
            continue
        if c[3].strip().lower() != owner.lower():
            if re.search(r"[0-9a-f]{7,40}", text):
                why = "a decisions.md row names a commit but is not signed by the owner (%s)" % owner
            continue
        covers = False
        for tok in re.findall(r"[0-9a-f]{7,40}(?:\.\.\.?[0-9a-f]{7,40})?", text):
            if ".." in tok:
                a, b = re.split(r"\.\.\.?", tok)
                ra, rb = resolve(top, a), resolve(top, b)
                if ra and rb and (sha == ra or sha in git(["rev-list", ra + ".." + rb], top)[1].split()):
                    covers = True
            else:
                r = resolve(top, tok)
                if r == sha:
                    covers = True
        if not covers:
            continue
        m = re.search(r"remediation(?:\s+commit)?[\s:=`]*([0-9a-f]{7,40})", text, re.I)
        rem = resolve(top, m.group(1)) if m else None
        if not rem:
            why = "the owner-signed row does not name a remediation commit that exists"
            continue
        if rem == sha or not is_ancestor(top, sha, rem) or not is_ancestor(top, rem, "HEAD"):
            why = "the remediation commit is not after the bypass and reachable from HEAD"
            continue
        real = real_doc_changes(top, cfg, rem)
        if not real:
            why = ("the remediation commit changed no file under %s/systems/ with a real "
                   "(non-whitespace) diff" % docs_dir)
            continue
        named = sorted(set(re.findall(re.escape(docs_dir) + r"/[\w./-]*?\.md", text)))
        if not named:
            why = "the owner-signed row does not name the doc path(s) it fixed (under %s/systems/)" % docs_dir
            continue
        bad = [d for d in named if d not in real]
        if bad:
            why = "the row names doc(s) the remediation commit did not really change: " + ", ".join(bad)
            continue
        stale = [d for d in named if (last_reviewed(top, rem, d) or "0000") < when]
        if stale:
            why = ("the named doc(s) have no `Last reviewed` date on or after the bypass (%s): %s"
                   % (when, ", ".join(stale)))
            continue
        return True, "", {"remediation": rem[:7], "row_date": c[0], "owner": c[3], "docs": named}
    return False, why, None


def main(argv):
    upstream = baseline = since = None
    as_json = record = False
    i = 0
    while i < len(argv):
        a = argv[i]
        if a == "--upstream" and i + 1 < len(argv):
            upstream = argv[i + 1]
            i += 1
        elif a == "--baseline" and i + 1 < len(argv):
            baseline = argv[i + 1]
            i += 1
        elif a == "--since" and i + 1 < len(argv):
            since = argv[i + 1]
            i += 1
        elif a == "--json":
            as_json = True
        elif a == "--record":
            record = True
        else:
            print(__doc__.split("Exit:")[0], file=sys.stderr)
            return 2
        i += 1
    rc, top = git(["rev-parse", "--show-toplevel"], os.getcwd())
    if rc != 0:
        print("This folder is not a git repository.", file=sys.stderr)
        return 2
    up = pick_upstream(top, upstream)
    if not up:
        print("No pushed history to check yet (no upstream branch found). Nothing is uncovered.")
        return 0
    rc, out = git(["rev-list", "--reverse", up], top)
    if rc != 0:
        print("Could not read the history of " + up + ".", file=sys.stderr)
        return 2
    pushed = out.split()
    if baseline is None:
        rc, out = git(["log", "--diff-filter=A", "--format=%H", "--", ".pdlc/config.json"], top)
        added = out.split()
        baseline = added[-1] if rc == 0 and added else None
    old = set()
    if baseline:
        rc, out = git(["rev-list", baseline], top)
        old = set(out.split()) if rc == 0 else set()

    # Where does the item-3 window start?
    notes = []
    window_ref, window_label = baseline, "setup"
    if since:
        if git(["rev-parse", "--verify", "-q", since + "^{commit}"], top)[0] != 0:
            print("--since %s is not a commit or tag in this repository." % since, file=sys.stderr)
            return 2
        window_ref, window_label = since, "--since " + since
    else:
        rel = latest_release(top)
        if rel:
            if git(["rev-parse", "--verify", "-q", rel[1] + "^{commit}"], top)[0] == 0:
                window_ref, window_label = rel[1], "the release signed %s (%s)" % (rel[0], rel[1])
            else:
                notes.append("The latest Releases row names '%s', which is not a commit here; "
                             "counting from setup instead." % rel[1])
    before = set()
    if window_ref and window_ref != baseline:
        rc, out = git(["rev-list", window_ref], top)
        before = set(out.split()) if rc == 0 else set()

    covered = set()
    log = os.path.join(top, ".pdlc", "hook-log")
    entries = 0
    if os.path.exists(log):
        with open(log, encoding="utf-8") as f:
            for line in f:
                p = line.split()
                if len(p) < 4:
                    continue
                entries += 1
                local, remote = p[2], p[3]
                spec = [local] if set(remote) <= {"0"} else [local, "^" + remote]
                rc, out = git(["rev-list"] + spec, top)
                if rc == 0:
                    covered.update(out.split())

    unlogged = [c for c in pushed if c not in covered and c not in old]
    fc = load_foundation_check()
    cfg = fc.load_config(top) if fc else None
    bypasses, earlier, compliant, cleared = [], [], [], []
    owner = owner_name(top)
    rows = decisions_rows(top)
    for c in unlogged:
        _, s = git(["log", "-1", "--format=%h %ad %s", "--date=short", c], top)
        item = {"sha": c, "summary": s}
        if fc is not None and commit_compliant(fc, top, c, cfg):
            compliant.append(item)
            continue
        ok, why, info = clearance(fc, top, cfg, c, owner, rows)
        item["status"] = "cleared" if ok else "uncleared"
        if ok:
            item.update(info)
        else:
            item["why"] = why
        if c in before:
            earlier.append(item)
        elif ok:
            cleared.append(item)
        else:
            bypasses.append(item)
    if fc is None:
        notes.append("foundation_check.py was not found next to this script, so unlogged commits "
                     "could not be re-checked and are all treated as bypasses.")

    changes = config_changes(top, window_ref) if window_ref else []

    if as_json:
        print(json.dumps({"upstream": up, "window_start": window_ref, "log_entries": entries,
                          "owner": owner, "bypasses": bypasses, "cleared_bypasses": cleared,
                          "earlier_bypasses": earlier,
                          "unlogged_compliant": compliant, "config_changes": changes,
                          "notes": notes}, indent=2))
        return 1 if bypasses else 0

    for n in notes:
        print("Note: " + n)
    if not bypasses and not cleared:
        print("No bypass since %s on %s (%d logged pushes)." % (window_label, up, entries))
    if bypasses:
        print("%d UNCLEARED bypass(es) on %s since %s: commits that reached the remote with no "
              "verified hook run and source changes without a Foundation doc change:" % (len(bypasses), up, window_label))
        for x in bypasses:
            print("  UNCLEARED  %s  (%s)" % (x["summary"], x["why"]))
        print("Most likely cause: a push made with --no-verify, or made before the hook was installed.")
        print("Release-checklist item 3 fails while any uncleared bypass is in this window. To clear one: "
              "bring the docs up to date, then have the owner sign a row in docs/decisions.md naming the "
              "range or commit, the reason and the remediation commit. Every bypass stays listed in "
              "'Hook bypasses' in PDLC_STATE.md permanently.")
        if record:
            first, last = bypasses[0], bypasses[-1]
            date = first["summary"].split()[1]
            print("\nRow for PDLC_STATE.md (fill in Reason and By; leave Cleared blank until the owner signs):")
            print("| %s | %s..%s |  |  |  |" % (date, first["sha"][:7], last["sha"][:7]))
    if cleared:
        print("\n%d CLEARED bypass(es) in this window. Item 3 passes for them, with a tension recorded "
              "(show it in the release record):" % len(cleared))
        for x in cleared:
            print("  CLEARED    %s  (remediation %s; decisions.md row %s; owner %s; docs %s)" %
                  (x["summary"], x["remediation"], x["row_date"], x["owner"], ", ".join(x["docs"])))
        if record:
            for x in cleared:
                print("| %s | %s | | | remediation %s; decisions.md %s; owner %s |" %
                      (x["summary"].split()[1], x["sha"][:7], x["remediation"], x["row_date"], x["owner"]))
    if earlier:
        print("\n%d earlier bypass(es), before %s. They do not fail item 3 now and stay on the record:" %
              (len(earlier), window_label))
        for x in earlier:
            tag = "CLEARED  " if x["status"] == "cleared" else "UNCLEARED"
            print("  %s  %s" % (tag, x["summary"]))
    if compliant:
        print("\n%d commit(s) are not in .pdlc/hook-log but are compliant (unlogged but compliant; "
              "informational, common on a fresh clone because the log is not committed):" % len(compliant))
        for x in compliant[:10]:
            print("  " + x["summary"])
        if len(compliant) > 10:
            print("  ... and %d more" % (len(compliant) - 10))
    if changes:
        crit = [c for c in changes if c["critical"]]
        print("\nWARNING: .pdlc/config.json changed since %s." % (window_label if window_ref else "setup"))
        for c in changes:
            print("  %s%s: %s -> %s" % ("[can disable the check] " if c["critical"] else "", c["key"],
                                       json.dumps(c["was"]), json.dumps(c["now"])))
        if crit:
            print("  source_globs, ignore_globs and docs_dir decide what the Foundation check looks at. "
                  "A change there can turn the check off without any bypass. Read it, and record why "
                  "it is right in docs/decisions.md before signing item 3.")
    return 1 if bypasses else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
