"""F5: validate dfx.py schema diff + adaptive queries on REAL Room schema drift (validation/room/*).

Truth files and fixed queries were written by hand from the apps' migration code before this evaluation
ran (see validation/room/README.md). Rows in the databases are synthetic (one per table).
Outputs: validation/results/diff_eval.csv, threshold_sweep.csv, query_eval.csv, summary.json
"""
import csv, json, sys, time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
import dfx  # noqa: E402

VAL = ROOT / "validation" / "room"
OUT = ROOT / "validation" / "results"
THRESHOLDS = [0.4, 0.5, 0.6, 0.7, 0.8]

def items_from_diff(diff, db):
    d = diff["dbs"].get(db)
    out = set()
    if d is None:
        return out
    for o, n in d["tables_renamed"].items():
        out.add(("table_renamed", o, n, "", ""))
    out |= {("table_removed", t, "", "", "") for t in d["tables_removed"]}
    out |= {("table_added", "", t, "", "") for t in d["tables_added"]}
    for t, c in d["tables"].items():
        out |= {("column_renamed", t, "", o, n) for o, n in c["columns_renamed"].items()}
        out |= {("column_removed", t, "", x, "") for x in c["columns_removed"]}
        out |= {("column_added", t, "", "", x) for x in c["columns_added"]}
        out |= {("type_changed", t, "", x, "") for x in c["type_changed"]}
    return out

def items_from_truth(tr):
    out = set()
    for c in tr["changes"]:
        k = c["kind"]
        if k == "table_renamed":
            out.add((k, c["table"], c["new_table"], "", ""))
        elif k == "table_removed":
            out.add((k, c["table"], "", "", ""))
        elif k == "table_added":
            out.add((k, "", c.get("new_table") or c["table"], "", ""))
        elif k == "column_renamed":
            out.add((k, c["table"], "", c["column"], c["new_column"]))
        elif k == "column_removed":
            out.add((k, c["table"], "", c["column"], ""))
        elif k == "column_added":
            out.add((k, c["table"], "", "", c.get("new_column") or c["column"]))
        elif k == "type_changed":
            out.add((k, c["table"], "", c["column"], ""))
    return out

def prf(found, truth):
    tp = len(found & truth)
    return tp, len(found - truth), len(truth - found)

def level(q, truth):
    """L0 none, L1 column-level drift in the queried table, L2 the table itself renamed/removed, L3 db file gone."""
    t = q["table"]
    kinds = {c["kind"] for c in truth["changes"] if c["table"] == t}
    if truth.get("db_removed"):
        return "L3"
    if kinds & {"table_renamed", "table_removed"}:
        return "L2"
    if kinds & {"column_renamed", "column_removed", "column_added", "type_changed"}:
        return "L1"
    return "L0"

def expected_mapping(q, truth):
    """Truth-side (table, columns) the adaptive query should use; table None if it should be flagged unmappable."""
    t = q["table"]
    ch = [c for c in truth["changes"] if c["table"] == t]
    if any(c["kind"] == "table_removed" for c in ch):
        return None, []
    nt = next((c["new_table"] for c in ch if c["kind"] == "table_renamed"), t)
    ren = {c["column"]: c["new_column"] for c in ch if c["kind"] == "column_renamed"}
    gone = {c["column"] for c in ch if c["kind"] == "column_removed"}
    return nt, [ren.get(c, c) for c in q["columns"] if c not in gone]

def main():
    OUT.mkdir(parents=True, exist_ok=True)
    diff_rows, sweep_rows, query_rows = [], [], []
    for truth_file in sorted(VAL.glob("*/truth_*.json")):
        app = truth_file.parent.name
        tr = json.loads(truth_file.read_text(encoding="utf-8"))
        old, new, db = tr["old"], tr["new"], tr["db"]
        s1 = dfx.schema_of(truth_file.parent / f"v{old}")
        s2 = dfx.schema_of(truth_file.parent / f"v{new}")
        truth = items_from_truth(tr)
        for thr in THRESHOLDS:
            dfx.RENAME_THRESHOLD = thr
            t0 = time.perf_counter()
            found = items_from_diff(dfx.diff_snapshots(s1, s2), db)
            secs = time.perf_counter() - t0
            tp, fp, fn = prf(found, truth)
            ren_f = {x for x in found if x[0].endswith("renamed")}
            ren_t = {x for x in truth if x[0].endswith("renamed")}
            rtp, rfp, rfn = prf(ren_f, ren_t)
            sweep_rows.append([app, old, new, thr, len(truth), tp, fp, fn, rtp, rfp, rfn, round(secs, 4)])
            if thr == 0.6:
                for x in sorted(found | truth):
                    diff_rows.append([app, old, new, *x, "TP" if x in found and x in truth else "FP" if x in found else "FN"])
        dfx.RENAME_THRESHOLD = 0.6
        diff = dfx.diff_snapshots(s1, s2)
        qf = truth_file.parent / f"fixed_queries_{old}.json"
        if not qf.exists():
            continue
        queries = json.loads(qf.read_text(encoding="utf-8"))
        res = dfx.run_queries(truth_file.parent / f"v{new}", queries, diff, OUT / "query_out" / f"{app}_{old}_{new}")
        for q, r in zip(queries, res):
            et, ec = expected_mapping(q, tr)
            ad = r["adaptive"]
            if et is None:
                correct = ad["error"] == "unmappable"
            else:
                sql = ad.get("sql") or ""
                correct = ad["ok"] and dfx.q_ident(et) in sql and all(dfx.q_ident(c) in sql for c in ec)
            query_rows.append([app, old, new, q["id"], level(q, tr), r["fixed"]["ok"], r["fixed"]["rows"], r["fixed"]["fields"],
                               ad["ok"], ad["rows"], ad["fields"], "correct" if correct else "WRONG",
                               ad["ok"] and not correct, round(r["fixed"]["seconds"], 5), round(ad["seconds"], 5),
                               "; ".join(ad["notes"])])
    dfx.write_csv(OUT / "threshold_sweep.csv", sweep_rows, ["app", "old", "new", "threshold", "truth_changes", "tp", "fp", "fn",
                                                             "rename_tp", "rename_fp", "rename_fn", "seconds"])
    dfx.write_csv(OUT / "diff_eval.csv", diff_rows, ["app", "old", "new", "kind", "table", "new_table", "column", "new_column", "verdict"])
    dfx.write_csv(OUT / "query_eval.csv", query_rows, ["app", "old", "new", "query", "level", "fixed_ok", "fixed_rows", "fixed_fields",
                                                        "adaptive_ok", "adaptive_rows", "adaptive_fields", "adaptive_mapping",
                                                        "adaptive_false_positive", "fixed_s", "adaptive_s", "notes"])
    summ = {}
    for thr in THRESHOLDS:
        rs = [r for r in sweep_rows if r[3] == thr]
        tp, fp, fn = (sum(r[i] for r in rs) for i in (5, 6, 7))
        rtp, rfp, rfn = (sum(r[i] for r in rs) for i in (8, 9, 10))
        summ[str(thr)] = {"tp": tp, "fp": fp, "fn": fn,
                          "precision": round(tp / (tp + fp), 3) if tp + fp else None,
                          "recall": round(tp / (tp + fn), 3) if tp + fn else None,
                          "rename_tp": rtp, "rename_fp": rfp, "rename_fn": rfn}
    lv = {}
    for L in ("L0", "L1", "L2", "L3"):
        rs = [r for r in query_rows if r[4] == L]
        lv[L] = {"queries": len(rs), "fixed_ok": sum(bool(r[5]) for r in rs), "adaptive_ok": sum(bool(r[8]) for r in rs),
                 "adaptive_correct": sum(r[11] == "correct" for r in rs), "adaptive_false_positive": sum(bool(r[12]) for r in rs),
                 "fixed_fields": sum(r[7] for r in rs), "adaptive_fields": sum(r[10] for r in rs),
                 "fixed_s": round(sum(r[13] for r in rs), 4), "adaptive_s": round(sum(r[14] for r in rs), 4)}
    (OUT / "summary.json").write_text(json.dumps({"diff_by_threshold": summ, "queries_by_level": lv,
                                                  "pairs": len({(r[0], r[1]) for r in sweep_rows})}, indent=2), encoding="utf-8")
    print(json.dumps({"diff_by_threshold": summ, "queries_by_level": lv}, indent=1))

if __name__ == "__main__":
    main()
