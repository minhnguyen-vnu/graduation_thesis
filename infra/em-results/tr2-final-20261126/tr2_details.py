import collections
import csv
import os
import re

BASE = os.path.dirname(os.path.abspath(__file__))
W2 = BASE

ARMS = [
    ("reports-api", "vuln", "t1-vuln", 20), ("reports-api", "fixed", "t1-fixed", 20),
    ("vampi-seeded", "vuln", "t2-ours-vuln", 20), ("vampi-seeded", "fixed", "t2-ours-fixed", 20),
    ("pyLoad", "vuln", "t2b-vuln", 5), ("pyLoad", "fixed", "t2b-fixed", 5),
    ("artifact-keeper", "vuln", "ak-vuln", 5), ("artifact-keeper", "fixed", "ak-fixed", 5),
]
TRIPLE = re.compile(r"triple on (\S+) \(victim '([^']*)', operator '([^']*)', transition (\S+), statuses ([0-9/]+)")
CODES = re.compile(r"codes ([0-9/-]+)\)")


def builder_lines(path):
    with open(path, errors="replace") as fh:
        return [line.rstrip("\n") for line in fh if line.startswith("* ")]


def mine(lines):
    c = collections.Counter()
    triples = []
    for line in lines:
        if line.startswith("* Assembled a stateful"):
            triples.append(TRIPLE.search(line).groups())
        elif "Discarded an UNCONFIRMED" in line:
            c["UNCONFIRMED"] += 1
        elif "Discarded a VOID" in line:
            c["VOID " + CODES.search(line).group(1)] += 1
        elif "Privilege-restore accepted" in line:
            c["restore accepted"] += 1
        elif "Privilege-restore refused" in line:
            c["restore refused"] += 1
        elif "re-login probe INCONCLUSIVE" in line:
            c["C4 INCONCLUSIVE: " + line.split("INCONCLUSIVE: ")[1]] += 1
        elif "victim is skipped" in line:
            c["victim skipped"] += 1
    return c, triples


for target, arm, tag, n in ARMS:
    logs = os.path.join(W2 if target == "artifact-keeper" else BASE, "logs")
    total = collections.Counter()
    print("== %s %s" % (target, arm))
    for seed in range(1, n + 1):
        c, triples = mine(builder_lines(os.path.join(logs, "%s-seed%d.log" % (tag, seed))))
        total += c
        void = sum(v for k, v in c.items() if k.startswith("VOID"))
        print("  seed %-2d triples %d UNCONFIRMED %d VOID %d | %s" % (
            seed, len(triples), c["UNCONFIRMED"], void,
            "; ".join("%s victim %s operator %s %s" % (t[0], t[1], t[2], t[4]) for t in triples)))
    for k in sorted(total):
        print("  total %s: %d" % (k, total[k]))
