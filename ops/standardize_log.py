"""Build branch main-standard: same commits, same trees, authors, dates; only the SUBJECT of commits that record an experiment gets the
prefix `exp(#N): `. N comes from an explicit '#N' in the subject (N an experiment issue) or from a model/folder name in the subject that
docs/experiments_map.tsv assigns to an issue. The old subject text stays after the prefix, so no result is invented.
usage: python ops/standardize_log.py plan   -> writes tmp/commit_plan.tsv (sha, new subject) and prints counts
       python ops/standardize_log.py build  -> branch main-standard via git filter-branch --msg-filter (main is not touched)
       python ops/standardize_log.py proof [--write-map] -> checks main vs main-standard (read-only unless --write-map)"""
import json, os, re, subprocess, sys
from pathlib import Path

P = Path(__file__).resolve().parent.parent
sh = lambda *a, **k: subprocess.run(a, cwd=P, capture_output=True, text=True, check=True, **k).stdout
mp = [l.split("\t") for l in (P / "docs/experiments_map.tsv").read_text().splitlines() if l and not l.startswith("#")]
exp_issues = {int(g[1]) for g in mp} | {n for n in range(28, 43)} | {4, 17, 18, 19, 21, 22, 23, 24, 25, 26, 27, 29, 30}
kw = [(re.compile(g[3]), int(g[1])) for g in mp if g[3] != "-" and g[0] not in ("rescore",)]
PLAN = P / "tmp/commit_plan.tsv"


def new_subject(subj):
    if re.match(r"exp\(#\d+\):", subj):
        return subj
    for n in map(int, re.findall(r"#(\d+)", subj)):
        if n in exp_issues:
            return f"exp(#{n}): {subj}"
    for tok in re.findall(r"[A-Za-z][\w.\-]{4,}", subj):
        for rx, n in kw:
            if rx.fullmatch(tok):
                return f"exp(#{n}): {subj}"
    return subj


def plan():
    rows = sh("git", "log", "--format=%H%x1f%s", "main").splitlines()
    PLAN.parent.mkdir(exist_ok=True)
    ch = [(h, s, new_subject(s)) for h, s in (r.split("\x1f", 1) for r in rows)]
    PLAN.write_text("".join(f"{h}\t{n}\n" for h, s, n in ch if n != s))
    print(len(rows), "commits;", sum(n != s for h, s, n in ch), "subjects change")
    for h, s, n in [c for c in ch if c[1] != c[2]][:12]:
        print(" old:", s[:110], "\n new:", n[:120])


def build():
    plan()
    sh("git", "branch", "-f", "main-standard", "main")
    env = {**os.environ, "FILTER_BRANCH_SQUELCH_WARNING": "1"}
    flt = f"python3 {P}/ops/standardize_log.py msg"
    subprocess.run(["git", "filter-branch", "-f", "--msg-filter", flt, "main-standard"], cwd=P, check=True, env=env)


def msg():   # called by filter-branch: stdin = message, GIT_COMMIT = old id
    mapping = dict(l.split("\t", 1) for l in PLAN.read_text().splitlines())
    m = sys.stdin.read()
    new = mapping.get(os.environ["GIT_COMMIT"])
    if new:
        first, _, rest = m.partition("\n")
        m = new + "\n" + rest
    sys.stdout.write(m)


def proof():
    OLD, NEW = os.environ.get("OLD_REF", "main"), os.environ.get("NEW_REF", "main-standard")   # after the push: OLD_REF=archive/before-standard-log-20261128-tip NEW_REF=main
    old = sh("git", "rev-list", "--topo-order", OLD).split()
    new = sh("git", "rev-list", "--topo-order", NEW).split()
    assert len(old) == len(new), (len(old), len(new))
    fmt = "%T%x1f%an%x1f%ae%x1f%aI%x1f%cn%x1f%cI%x1f%P%x1f%s"
    o = {h: sh("git", "show", "-s", f"--format={fmt}", h).strip().split("\x1f") for h in old}
    n = {h: sh("git", "show", "-s", f"--format={fmt}", h).strip().split("\x1f") for h in new}
    pairs = list(zip(old, new))   # identical topology, so topo order pairs them
    changed, bad = [], 0
    for a, b in pairs:
        ta, tb = o[a], n[b]
        if ta[:6] != tb[:6]:
            bad += 1
            print("MISMATCH", a, b)
        if ta[7] != tb[7]:
            changed.append((a, b))
    diff = sh("git", "diff", "--stat", OLD, NEW).strip()
    if "--write-map" in sys.argv:   # run once after the new history is pushed, then commit the map on top
        (P / "docs/commit_map.tsv").write_text("old_id\tnew_id\n" + "".join(f"{a}\t{b}\n" for a, b in pairs))
    print(f"commits: {len(old)} old, {len(new)} new; pairs with different tree/author/date/committer: {bad}; git diff between tips: {'EMPTY' if not diff else diff[:200]}; messages changed: {len(changed)}")
    for a, b in changed[:10]:
        print(" old:", o[a][7][:110], "\n new:", n[b][7][:125])


if __name__ == "__main__":
    {"plan": plan, "build": build, "proof": proof, "msg": msg}[sys.argv[1]]()
