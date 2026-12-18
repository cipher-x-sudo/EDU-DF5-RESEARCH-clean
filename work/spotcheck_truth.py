"""Independent check of the F5 ground-truth labels (written by a separate AI agent).

For every label in validation/room/*/truth_*.json "changes":
  schema check   - the change is visible in the two Room schema JSONs (old N, new N+1)
  evidence check - the cited source file exists in validation/_src and the cited lines mention the label's names
Writes validation/results/spotcheck.csv. Run: python work/spotcheck_truth.py
"""
import csv, json, re, subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
V = ROOT / "validation"
SRC = {"homeassistant": "home-assistant_android", "newpipe": "NewPipe", "tusky": "Tusky"}

def schema(app, n):
    db = json.loads((V / "room" / app / "schemas" / f"{n}.json").read_text(encoding="utf-8"))["database"]
    return {e["tableName"]: {f["columnName"]: f["affinity"] for f in e["fields"]} for e in db["entities"]}

def check_schema(c, old, new):
    t, nt = c["table"], c.get("new_table", c["table"])
    k = c["kind"]
    if k == "table_added":
        return t not in old and t in new
    if k == "table_removed":
        return t in old and t not in new
    if k == "table_renamed":
        return t in old and t not in new and nt in new and nt not in old
    o, n = old.get(t, {}), new.get(nt, {})
    if k == "column_added":
        return c["column"] not in o and c["column"] in n
    if k == "column_removed":
        return c["column"] in o and c["column"] not in n
    if k == "column_renamed":
        return c["column"] in o and c["column"] not in n and c["new_column"] in n and c["new_column"] not in o
    if k == "type_changed":
        nc = c.get("new_column", c["column"])
        return o.get(c["column"]) == c["old_type"] and n.get(nc) == c["new_type"]
    return None

def check_evidence(app, c):
    """Every 'path:lines' citation exists and its lines mention one of the label's names."""
    names = {c.get(x) for x in ("table", "new_table", "column", "new_column")} - {None}
    # "path:12-14 ..." or "path Migration36to37 @RenameColumn :442-446"
    cites = re.findall(r"([\w./-]+\.(?:kt|java))[^:;]*?:([\d,\- ]+\d)", c["evidence"])
    if not cites:
        return "no file:line cited (schema-only evidence)"
    auto = named = False
    for path, spec in cites:
        # blobless clones at the commit named in validation/room/SOURCES.md: read the file from that commit
        r = subprocess.run(["git", "-C", str(V / "_src" / SRC[app]), "show", f"HEAD:{path}"], capture_output=True)
        if r.returncode:
            return f"missing {path}"
        lines = r.stdout.decode("utf-8", "replace").splitlines()
        want = set()
        for part in re.split(r"[ ,]+", spec):
            a, _, b = part.partition("-")
            want.update(range(int(a), int(b or a) + 1))
        text = "\n".join(lines[i - 1] for i in want if 0 < i <= len(lines))
        if any(nm.lower() in text.lower() for nm in names):
            named = True
            continue
        if "AutoMigration" in text:  # Room generates the change from the two schema JSONs; the line only declares it
            auto = True
            continue
        return f"lines {path}:{spec} do not mention {sorted(names)}"
    return "ok (AutoMigration declaration; the change itself is only in the schema JSONs)" if auto and not named else "ok"

rows = []
for tf in sorted(V.glob("room/*/truth_*.json")):
    tr = json.loads(tf.read_text(encoding="utf-8"))
    app = tf.parent.name
    old, new = schema(app, tr["old"]), schema(app, tr["new"])
    for c in tr["changes"]:
        rows.append([app, f"{tr['old']}-{tr['new']}", c["kind"], c["table"], c.get("column", ""), c.get("new_table", c.get("new_column", "")),
                     check_schema(c, old, new), check_evidence(app, c)])
out = V / "results" / "spotcheck.csv"
with open(out, "w", newline="", encoding="utf-8") as f:
    w = csv.writer(f)
    w.writerow(["app", "pair", "kind", "table", "column", "new_name", "schema_check", "evidence_check"])
    w.writerows(rows)
assert len(rows) == 46, len(rows)
print(f"{len(rows)} labels; schema check true: {sum(r[6] is True for r in rows)}; "
      f"evidence ok: {sum(r[7].startswith('ok') for r in rows)} "
      f"(of which AutoMigration-only: {sum(r[7].startswith('ok (') for r in rows)}); -> {out.relative_to(ROOT)}")
for r in rows:
    if r[6] is not True or not r[7].startswith("ok"):
        print("  ", r)
