import csv, hashlib, json, math, os, sys

import thu_vien as V

OUT = sys.argv[1] if len(sys.argv) > 1 else os.path.join(V.KET_QUA, "nua-thi.txt")
lines = []


def say(s):
    print(s)
    lines.append(s)


def binom_cdf(k, n, p):
    return sum(math.comb(n, i) * p ** i * (1 - p) ** (n - i) for i in range(k + 1))


def bisect(f):
    a, b = 0.0, 1.0
    for _ in range(100):
        m = (a + b) / 2
        if f(m):
            a = m
        else:
            b = m
    return a


def cp(k, n):
    lo = 0.0 if k == 0 else bisect(lambda p: 1 - binom_cdf(k - 1, n, p) < 0.025)
    hi = 1.0 if k == n else bisect(lambda p: binom_cdf(k, n, p) > 0.025)
    return lo, hi


def pct(k, n):
    lo, hi = cp(k, n)
    return "%d/%d = %.1f%%, CP 95%% %.1f–%.1f%%" % (k, n, 100.0 * k / n, 100 * lo, 100 * hi)


def main():
    if os.path.exists(OUT):
        sys.exit("output exists: " + OUT)
    say("mo hinh: %s, sha256 %s" % (os.path.relpath(V.MO_HINH, V.HERE),
                                    hashlib.sha256(open(V.MO_HINH, "rb").read()).hexdigest()[:16]))
    m = V.read_model(V.MO_HINH)
    ops = {}
    for line in open(os.path.join(V.DU_LIEU, "op-thi.jsonl")):
        if line.strip():
            r = json.loads(line)
            ops[r["row_id"]] = {"method": r["method"], "path": r["path"], "fields": V.row_fields(r)}
    lab = {r["row_id"]: r for r in csv.DictReader(open(os.path.join(V.NHAN, "nhan-thi.csv")))}
    if len(ops) != 8674 or set(ops) != set(lab):
        sys.exit("expected 8674 test ops matching nhan-thi.csv, got %d" % len(ops))
    s = {k: V.score(m, "op", V.op_feats(o)) for k, o in ops.items()}

    T = [k for k, r in lab.items() if r["T"] == "1"]
    N = [k for k, r in lab.items() if r["T"] == "0"]
    pos = [k for k in ops if s[k] > 0]
    caught = [k for k in T if s[k] > 0]
    wrong = [k for k in pos if lab[k]["T"] == "0"]

    say("")
    say("Phan thi: %d op, %d op T, %d op N; diem op = prior + tong trong so bang op; chon khi diem > 0" % (len(ops), len(T), len(N)))
    say("Bat duoc: op T co diem > 0                  %s" % pct(len(caught), len(T)))
    say("So op diem > 0                              %d" % len(pos))
    say("Bao nham: op diem > 0 ma nhan cuoi N        %s" % pct(len(wrong), len(pos)))
    say("So spec co it nhat mot op diem > 0          %d" % len({lab[k]["spec_id"] for k in pos}))

    with open(OUT, "w") as fh:
        fh.write("\n".join(lines) + "\n")
    print(OUT)


if __name__ == "__main__":
    main()
