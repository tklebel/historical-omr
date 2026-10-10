"""All same-work title pairs from fw6.py + fw6b.py, run on new (2b968c5) and old (8ecaca7) firewall -> arrangement_pairs.jsonl"""
import json, subprocess, sys
ns = {}; exec("pairs = " + open("fw6.py").read().split("pairs = ",1)[1].split("\nfor n,")[0], ns); P = [(a, b) for a, b, _ in ns["pairs"]]
ns2 = {}; exec("pairs = " + open("fw6b.py").read().split("pairs = ",1)[1].split("\nfor a,b")[0], ns2); P += ns2["pairs"]
def run(path):
    code = f"""import sys,json; sys.path.insert(0,{path!r})
from firewall.keys import find_links, clean_split
for a,b in json.loads(sys.stdin.read()):
    it={{"t":{{"split":"test","meta":a}},"r":{{"split":"train","meta":b}}}}
    print(bool(clean_split(it,find_links(it,60,0.3))[1]))"""
    out = subprocess.run([sys.executable, "-c", code], input=json.dumps(P), capture_output=True, text=True, check=True).stdout.split()
    return [o == "True" for o in out]
new, old = run("/tmp/claude-1004/-data-nfs-ruggsea-historical-omr/9f164670-b1a7-40ab-8562-fd9fd5721887/scratchpad/a6/r6"), run("old")
with open("arrangement_pairs.jsonl", "w") as f:
    for (a, b), n, o in zip(P, new, old):
        f.write(json.dumps({"test": a, "train": b, "same_work": True, "linked_8ecaca7": o, "linked_2b968c5": n}) + "\n")
print(f"{len(P)} pairs; linked old {sum(old)}, linked new {sum(new)}, regressed (old linked, new not) {sum(o and not n for o, n in zip(old, new))}, leak in both {sum(not o and not n for o, n in zip(old, new))}")
