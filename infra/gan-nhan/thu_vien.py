import csv, io, json, math, os, re, subprocess
from collections import defaultdict

HERE = os.path.dirname(os.path.abspath(__file__))
DU_LIEU = os.path.join(HERE, "du-lieu")
NHAN = os.path.join(HERE, "nhan")
KET_QUA = os.path.join(HERE, "ket-qua")
MO_HINH = os.path.join(KET_QUA, "stateful-authz-model.csv")

PRIOR = "__prior__"
MIN_PROVIDERS = 2
MIN_LEN = 4
TABLES = ["op", "role", "victim", "low", "high", "lowstr", "highstr"]
OP_F_LOCS = ("query", "body")

WRITE = ("post", "put", "patch", "delete")
MAX_DEPTH = 3
MAX_FIELDS = 80
MAX_ENUM = 12
ENVELOPE_KEYS = ("data", "attributes")
ENVELOPE_SIBLINGS = {"attributes", "relationships", "type", "id", "links", "meta", "included"}


def tokens(text):
    out = set()
    for piece in re.split(r'[^A-Za-z0-9]+', text):
        if not piece:
            continue
        for t in re.findall(r'[A-Z]+(?![a-z])|[A-Z][a-z0-9]*|[a-z0-9]+', piece):
            t = t.lower()
            if len(t) >= MIN_LEN and not t.isdigit():
                out.add(t)
    return out


def value_tokens(raw):
    parts = re.sub(r"([a-z0-9])([A-Z])", r"\1 \2", raw)
    parts = re.sub(r"([A-Z]+)([A-Z][a-z])", r"\1 \2", parts)
    out = set()
    for t in re.split(r"[^A-Za-z0-9]+", parts):
        t = t.lower()
        if len(t) > 4 and t.endswith("s"):
            t = t[:-1]
        if len(t) >= 4:
            out.add(t)
    return out


def leaf(name):
    return name.split(".")[-1].replace("[]", "")


def gene_kind(f):
    t = f["type"]
    if t == "boolean":
        return "bool"
    if f["enum"]:
        return "enum"
    if t in ("integer", "number"):
        return "num"
    if t == "string":
        return "str"
    if t.startswith("array"):
        return "array"
    if t == "object":
        return "object"
    return "other"


def field(loc, name, typ, enum):
    f = {"loc": loc, "name": name, "key": "%s:%s" % (loc, name), "leaf": leaf(name).lower(),
         "raw_leaf": leaf(name), "type": typ, "enum": [str(v) for v in enum]}
    f["kind"] = gene_kind(f)
    return f


def row_fields(r):
    return [field(f["loc"], f["name"], f["type"], f["enum"]) for f in r["fields"] if f["name"] != "(body)"]


def load_labels(path):
    lab = {}
    for r in csv.DictReader(open(path)):
        split = lambda s: [x.strip() for x in (s or "").split("|") if x.strip()]
        lab[r["row_id"].strip()] = {"T": (r.get("T") or "0").strip() == "1", "victim": split(r.get("victim")),
                                    "role": split(r.get("role")), "order": (r.get("order") or "").strip()}
    return lab


def load_ops(keep):
    prov = {r["spec_id"]: r["provider"] for r in csv.DictReader(open(os.path.join(DU_LIEU, "spec-provider.csv")))}
    ops = []
    for line in open(os.path.join(DU_LIEU, "op-hoc.jsonl")):
        r = json.loads(line)
        if r["row_id"] not in keep:
            continue
        ops.append({"row_id": r["row_id"], "spec": r["spec_id"], "provider": prov[r["spec_id"]], "method": r["method"],
                    "path": r["path"], "fields": row_fields(r), "pos": r.get("pos") or 0})
    ops.sort(key=lambda o: (o["spec"], o["pos"], o["row_id"]))
    return ops


def op_feats(op):
    fs = {"v:" + op["method"]}
    fs |= {"p:" + t for t in tokens(op["path"])}
    for f in op["fields"]:
        if f["loc"] in OP_F_LOCS:
            fs |= {"f:" + t for t in tokens(f["raw_leaf"])}
    return fs


def field_feats(f):
    fs = {"k:" + f["kind"], "l:" + f["loc"], "w:" + f["leaf"]}
    fs |= {"n:" + t for t in tokens(f["raw_leaf"])}
    for p in [p.replace("[]", "") for p in f["name"].split(".")[:-1]]:
        fs |= {"a:" + t for t in tokens(p)}
    for v in f["enum"]:
        fs |= {"e:" + t for t in tokens(str(v))}
    return fs


def naive_bayes(docs):
    npos = sum(1 for _, _, pos in docs if pos)
    nneg = len(docs) - npos
    dp, dn, pv = defaultdict(int), defaultdict(int), defaultdict(set)
    for fs, prov, pos in docs:
        for t in fs:
            if pos:
                dp[t] += 1
                pv[t].add(prov)
            else:
                dn[t] += 1
    w = {t: math.log((dp[t] + 1) / (npos + 2)) - math.log((dn[t] + 1) / (nneg + 2))
         for t in dp if len(pv[t]) >= MIN_PROVIDERS}
    return w, math.log(npos / nneg)


def op_docs(ops, lab):
    return [(op_feats(o), o["provider"], lab[o["row_id"]]["T"]) for o in ops]


def role_docs(ops, lab):
    out = []
    for o in ops:
        L = lab[o["row_id"]]
        if not L["T"]:
            continue
        for f in o["fields"]:
            out.append((field_feats(f), o["provider"], f["key"] in L["role"]))
    return out


def victim_docs(ops, lab):
    out = []
    for o in ops:
        L = lab[o["row_id"]]
        if not L["T"] or not L["victim"] or L["victim"] == ["self"]:
            continue
        for f in o["fields"]:
            out.append((field_feats(f), o["provider"], f["key"] in L["victim"]))
    return out


def order_docs(ops, lab):
    enums = []
    for op in ops:
        l = lab.get(op["row_id"])
        if not l or not l["T"] or "<" not in l["order"]:
            continue
        levels = [[x.strip().lower() for x in g.split("=") if x.strip()] for g in l["order"].split("<")]
        if len(levels) < 2:
            continue
        enums.append((levels, op["provider"]))
    return enums


def order_items(ops, lab, side):
    items, cand = [], set()
    for levels, p in order_docs(ops, lab):
        tgt = levels[0] if side == "low" else levels[-1]
        for lv in levels:
            for v in lv:
                items.append((v, lv is tgt, p))
                if lv is tgt:
                    cand |= value_tokens(v)
                    cand.add(v)
    return items, cand


def score_items(items, cand):
    st = {}
    for w in cand:
        dp = dn = 0
        pp, ap = set(), set()
        for n, pos, p in items:
            if w in n:
                ap.add(p)
                if pos:
                    dp += 1
                    pp.add(p)
                else:
                    dn += 1
        if dp:
            st[w] = {"score": (dp + 1) / (dp + dn + 2) * len(pp) / (len(pp) + 1), "dp": dp, "dn": dn,
                     "ncc": len(pp), "anyp": len(ap)}
    return st


def build(items, cand, ncc_min):
    st = score_items(items, cand)
    ws = {w for w, s in st.items() if s["ncc"] >= ncc_min}
    ws = {w for w in ws if not any(o != w and len(o) < len(w) and o in w for o in ws)}
    return {w: st[w] for w in ws}


def model(ops, lab):
    m = {}
    for name, docs in (("op", op_docs), ("role", role_docs), ("victim", victim_docs)):
        w, prior = naive_bayes(docs(ops, lab))
        m[name] = dict(w)
        m[name][PRIOR] = prior
    for side in ("low", "high"):
        r = build(*order_items(ops, lab, side), 1)
        m[side] = {k: v["score"] for k, v in r.items()}
        m[side + "str"] = {k: v["score"] for k, v in r.items() if v["ncc"] >= 2}
    return m


def render(m):
    buf = io.StringIO()
    buf.write("table,feature,weight\n")
    for t in TABLES:
        rows = m[t]
        keys = ([PRIOR] if PRIOR in rows else []) + sorted(k for k in rows if k != PRIOR)
        for k in keys:
            if any(c in k for c in ',"\r\n'):
                raise ValueError("feature %r of table %s cannot be written as a plain CSV cell" % (k, t))
            buf.write("%s,%s,%r\n" % (t, k, rows[k]))
    return buf.getvalue()


def read_model(path):
    m = {}
    for r in csv.DictReader(open(path)):
        m.setdefault(r["table"], {})[r["feature"]] = float(r["weight"])
    return m


def score(m, table, feats):
    t = m[table]
    return t[PRIOR] + sum(t.get(f, 0.0) for f in feats)


def load_spec(path):
    if path.endswith((".yaml", ".yml")):
        r = subprocess.run(["ruby", "-ryaml", "-rjson", "-e",
                            "print JSON.dump(YAML.safe_load(File.read(ARGV[0]), aliases: true))", path],
                           capture_output=True, text=True, timeout=180)
        if r.returncode:
            raise ValueError(r.stderr.strip()[:100])
        return json.loads(r.stdout)
    with open(path, encoding="utf-8", errors="replace") as f:
        return json.load(f)


def deref(doc, node, depth=0):
    while isinstance(node, dict) and "$ref" in node and depth < 12:
        ref = node["$ref"]
        if not ref.startswith("#/"):
            return {}
        cur = doc
        for seg in ref[2:].split("/"):
            seg = seg.replace("~1", "/").replace("~0", "~")
            if not isinstance(cur, dict) or seg not in cur:
                return {}
            cur = cur[seg]
        node, depth = cur, depth + 1
    return node if isinstance(node, dict) else {}


def _inner(doc, node):
    n = deref(doc, node)
    if n.get("type") == "array" and isinstance(n.get("items"), dict):
        n = deref(doc, n["items"])
    return n


def unwrap_envelope(doc, s, depth=0):
    if depth >= 4 or not isinstance(s, dict):
        return s
    props = s.get("properties") or {}
    if not props:
        return s
    if len(props) == 1 and list(props)[0] in ENVELOPE_KEYS:
        inner = _inner(doc, props[list(props)[0]])
        if inner.get("properties"):
            return unwrap_envelope(doc, inner, depth + 1)
        return s
    if "attributes" in props and set(props) <= ENVELOPE_SIBLINGS:
        merged = {}
        merged.update((_inner(doc, props["attributes"]).get("properties") or {}))
        if "relationships" in props:
            merged.update((_inner(doc, props["relationships"]).get("properties") or {}))
        if merged:
            return unwrap_envelope(doc, dict(s, properties=merged), depth + 1)
    return s


def merged(doc, sch, depth=0):
    s = deref(doc, sch)
    if depth > 6 or not isinstance(s, dict):
        return {}
    parts = [p for k in ("allOf", "oneOf", "anyOf") for p in (s.get(k) or [])]
    if not parts:
        return s
    props = dict(s.get("properties") or {})
    out = dict(s)
    for p in parts:
        m = merged(doc, p, depth + 1)
        for k, v in (m.get("properties") or {}).items():
            props.setdefault(k, v)
        for k in ("type", "enum", "items"):
            if k in m and k not in out:
                out[k] = m[k]
    out["properties"] = props
    return out


def type_of(s):
    t = s.get("type")
    if isinstance(t, list):
        t = next((x for x in t if x != "null"), t[0] if t else "")
    if not t and s.get("properties"):
        t = "object"
    if not t and s.get("enum"):
        t = "string"
    return t or "any"


def enum_of(s):
    e = s.get("enum")
    if isinstance(e, list):
        return [str(v) for v in e if v is not None][:MAX_ENUM]
    return []


def walk(doc, name, sch, depth, out):
    s = merged(doc, sch)
    t = type_of(s)
    if t == "array" and isinstance(s.get("items"), dict):
        it = merged(doc, s["items"])
        it_t = type_of(it)
        out.append(("body", name, "array<%s>" % it_t, enum_of(it) or enum_of(s)))
        if it.get("properties") and depth < MAX_DEPTH:
            for k, v in it["properties"].items():
                walk(doc, "%s[].%s" % (name, k), v, depth + 1, out)
        return
    out.append(("body", name, t, enum_of(s)))
    if s.get("properties") and depth < MAX_DEPTH:
        for k, v in s["properties"].items():
            walk(doc, "%s.%s" % (name, k), v, depth + 1, out)


def body_schema(doc, op):
    rb = deref(doc, op.get("requestBody") or {})
    for ct in (rb.get("content") or {}).values():
        if isinstance(ct, dict) and ct.get("schema"):
            return ct["schema"]
    for pm in op.get("parameters") or []:
        pm = deref(doc, pm)
        if pm.get("in") == "body" and pm.get("schema"):
            return pm["schema"]
    return None


def fields_of(doc, item, op):
    out = []
    params = [deref(doc, x) for x in ((item.get("parameters") or []) + (op.get("parameters") or []))]
    seen = set()
    for loc in ("path", "query", "formData"):
        for x in params:
            if x.get("in") != loc or not x.get("name") or (loc, x["name"]) in seen:
                continue
            seen.add((loc, x["name"]))
            s = merged(doc, x.get("schema") or x)
            t = type_of(s)
            e = enum_of(s)
            if t == "array" and isinstance(s.get("items"), dict):
                it = merged(doc, s["items"])
                t, e = "array<%s>" % type_of(it), enum_of(it) or e
            out.append(("body" if loc == "formData" else loc, x["name"], t, e))
    sch = body_schema(doc, op)
    if sch is not None:
        s = merged(doc, sch)
        if type_of(s) == "array" and isinstance(s.get("items"), dict):
            s = merged(doc, s["items"])
        s = unwrap_envelope(doc, s)
        props = s.get("properties") or {}
        if props:
            for k, v in props.items():
                walk(doc, k, v, 1, out)
        else:
            out.append(("body", "(body)", type_of(s), enum_of(s)))
    return out[:MAX_FIELDS], max(0, len(out) - MAX_FIELDS)


def ops_of(doc):
    res = []
    for p, item in (doc.get("paths") or {}).items():
        if not isinstance(item, dict):
            continue
        for m, op in item.items():
            if m.lower() in WRITE and isinstance(op, dict):
                res.append((m.upper(), p, item, op))
    res.sort(key=lambda r: (r[1], r[0]))
    return res


def spec_ops(path):
    doc = load_spec(path)
    ops = []
    for m, p, item, op in ops_of(doc):
        flds, _ = fields_of(doc, item, op)
        ops.append({"method": m, "path": p,
                    "fields": [field(loc, name, t, e) for loc, name, t, e in flds if name != "(body)"]})
    return ops
