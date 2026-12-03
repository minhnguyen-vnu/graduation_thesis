import os, sys
from collections import defaultdict

import thu_vien as V

OUT = sys.argv[1] if len(sys.argv) > 1 else V.MO_HINH


def main():
    if os.path.exists(OUT):
        sys.exit("output exists: " + OUT)
    lab = V.load_labels(os.path.join(V.NHAN, "nhan-hoc.csv"))
    ops = V.load_ops(set(lab))
    if len(lab) != 10381 or len(ops) != 10381:
        sys.exit("expected 10381 labels and ops, got %d and %d" % (len(lab), len(ops)))
    text = V.render(V.model(ops, lab))
    with open(OUT, "w", newline="") as fh:
        fh.write(text)
    counts = defaultdict(int)
    for line in text.splitlines()[1:]:
        counts[line.split(",")[0]] += 1
    print("ops %d T %d rows per table %s" % (len(ops), sum(lab[o["row_id"]]["T"] for o in ops), dict(counts)))
    print(OUT)


if __name__ == "__main__":
    main()
