import os, sys

import thu_vien as V

SPEC = os.path.join(V.DU_LIEU, "spec-target")
TARGETS = [
    ("reports-api", "reports-api.json", "PUT", "/users/{username}/role"),
    ("vampi-seeded", "vampi-seeded.yml", "PUT", "/users/v1/{username}/role"),
    ("pyload", "pyload.json", "POST", "/api/set_user_permission"),
    ("artifact-keeper", "artifact-keeper.json", "PATCH", "/api/v1/users/{id}"),
]
WRITE = ("PUT", "PATCH", "POST", "DELETE")


def value_score(m, table, v):
    v = v.lower()
    hits = [w for k, w in m[table].items() if k in v]
    return max(hits) if hits else 0.0


def role_field(m, op):
    best, bs = None, 0.0
    for f in op["fields"]:
        if f["loc"] == "path":
            continue
        s = V.score(m, "role", V.field_feats(f))
        if s > bs:
            best, bs = f, s
    return best, bs


def victim_field(m, op, role):
    best, bs = None, 0.0
    for f in op["fields"]:
        if f["kind"] not in ("str", "num") or (role and f["key"] == role["key"]):
            continue
        s = V.score(m, "victim", V.field_feats(f))
        if best is None or s > bs:
            best, bs = f, s
    return best, bs


def reduced(m, f):
    if f is None:
        return []
    k = f["kind"]
    if k == "enum":
        return sorted(f["enum"], key=lambda v: -(value_score(m, "low", v) - value_score(m, "high", v)))
    if k == "bool":
        return ["false"]
    if k == "array":
        return ["[]"]
    if k == "num":
        return ["1", "0", "2"]
    if k == "str":
        return [w for w, _ in sorted(m["lowstr"].items(), key=lambda x: -x[1])]
    return []


def analyse(m, ops):
    guard = sorted((o for o in ops if o["method"] in WRITE and V.score(m, "op", V.op_feats(o)) > 0),
                   key=lambda o: -V.score(m, "op", V.op_feats(o)))
    out = []
    for o in guard:
        rf, rs = role_field(m, o)
        vf, vs = victim_field(m, o, rf)
        red = reduced(m, rf)
        out.append({"op": "%s %s" % (o["method"], o["path"]), "score": V.score(m, "op", V.op_feats(o)),
                    "role": rf["key"] if rf else None, "role_kind": rf["kind"] if rf else None,
                    "victim": vf["key"] if vf else None, "reduced": red, "viable": bool(red)})
    return out


def block(rows, true):
    via = [r for r in rows if r["viable"]]
    pos = next((i + 1 for i, r in enumerate(via) if r["op"] == true), None)
    t = next((r for r in rows if r["op"] == true), None)
    out = ["  qua guard %d, viable %d, transition that hang %s trong viable" % (len(rows), len(via), pos)]
    if t:
        out.append("      score %.2f role %s (%s) victim %s reduced %s" % (t["score"], t["role"], t["role_kind"], t["victim"], t["reduced"][:6]))
    for i, r in enumerate(via[:6], 1):
        out.append("      viable #%d %-45s %.2f role %s" % (i, r["op"], r["score"], r["role"]))
    return out, pos, t


def main():
    m = V.read_model(V.MO_HINH)
    summary = []
    for name, fname, meth, path in TARGETS:
        ops = V.spec_ops(os.path.join(SPEC, fname))
        true = "%s %s" % (meth, path)
        if not any("%s %s" % (o["method"], o["path"]) == true for o in ops):
            sys.exit("%s: transition %s missing from spec" % (name, true))
        print("")
        print("== %s (%d op ghi), transition that: %s" % (name, sum(o["method"] in WRITE for o in ops), true))
        lines, pos, t = block(analyse(m, ops), true)
        for l in lines:
            print(l)
        summary.append((name, t, pos))

    print("")
    print("Tom tat: diem op cua transition that, hang trong cac op dung duoc")
    for name, t, pos in summary:
        print("  %-16s %s hang %s" % (name, "%.2f" % t["score"] if t else "<= 0 (khong qua guard)", pos))


main()
