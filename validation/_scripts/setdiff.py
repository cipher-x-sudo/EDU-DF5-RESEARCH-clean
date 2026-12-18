"""Print raw name-set differences between two Room schema JSONs (input for hand labelling).
Usage: python -I setdiff.py old.json new.json"""
import json, sys


def load(p):
    d = json.load(open(p, encoding="utf-8"))["database"]
    t = {}
    for e in d["entities"]:
        t[e["tableName"]] = {
            "cols": {f["columnName"]: (f.get("affinity"), f.get("notNull"), f.get("defaultValue")) for f in e["fields"]},
            "pk": e.get("primaryKey"),
            "idx": {i["name"]: (i["unique"], tuple(i["columnNames"])) for i in e.get("indices", [])},
            "fks": e.get("foreignKeys", []),
        }
    return t


a, b = load(sys.argv[1]), load(sys.argv[2])
print("tables only old:", sorted(set(a) - set(b)))
print("tables only new:", sorted(set(b) - set(a)))
for t in sorted(set(a) & set(b)):
    ca, cb = a[t]["cols"], b[t]["cols"]
    out = []
    if set(ca) - set(cb): out.append(f"  cols only old: {sorted(set(ca) - set(cb))}")
    if set(cb) - set(ca): out.append(f"  cols only new: {sorted(set(cb) - set(ca))}")
    for c in sorted(set(ca) & set(cb)):
        if ca[c] != cb[c]: out.append(f"  {c}: {ca[c]} -> {cb[c]}")
    if a[t]["pk"] != b[t]["pk"]: out.append(f"  pk: {a[t]['pk']} -> {b[t]['pk']}")
    if a[t]["idx"] != b[t]["idx"]: out.append(f"  idx: {a[t]['idx']} -> {b[t]['idx']}")
    if a[t]["fks"] != b[t]["fks"]: out.append(f"  fks changed")
    if out: print(t); print("\n".join(out))
for t in sorted(set(b) - set(a)):
    print("NEW", t, list(b[t]["cols"]), "idx", b[t]["idx"])
for t in sorted(set(a) - set(b)):
    print("OLD", t, list(a[t]["cols"]), "idx", a[t]["idx"])
