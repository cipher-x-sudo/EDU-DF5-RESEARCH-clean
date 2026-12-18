"""Aggregate R2 runs into results/*.csv (every number in the report comes from these files).

results/r2_runs.csv      one row per run (wipe outcome, trace sources, raw markers)
results/f1_controls.csv  per app x trace source: control A / control B / each wiper condition (min-max over reps),
                         and 'wiper-specific' = present in a wiper run and in no control run (A, B, C or D);
                         'specific_vs_B_only' keeps the R2 rule (absent in B only) to show what C and D changed
results/f2_content.csv   raw marker counts per condition (pre / post original blocks / post whole filesystem)
"""
import csv, json, re, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CASES, OUT = ROOT / "cases", ROOT / "results"
INVALID_RAW = {"ctlB_shredder_r1"}  # stale block-device cache, see cases/ctlB_shredder_r1/INVALID_RAWSCAN.txt
COND = [  # (regex, app, condition label)
    (r"ctlA_(shredder|ashes|extirpater)_r\d+", None, "A: no wipe"),
    (r"ctlB_(shredder|ashes|extirpater)_r\d+", None, "B: plain delete"),
    (r"ctlC_(shredder|ashes|extirpater)_r\d+", None, "C: file-manager delete"),
    (r"ctlD_(shredder|ashes|extirpater)_r\d+", None, "D: benign app, no delete"),
    (r"shr10_r\d+", "shredder", "Shredder 1.0"),
    (r"shr161_r\d+", "shredder", "Shredder 1.6.1 (fresh; different signing key)"),
    (r"ash100_r\d+", "ashes", "Ashes 1.0.0"),
    (r"ash110up_r\d+", "ashes", "Ashes 1.1.0 (in-place upgrade)"),
    (r"ash110fr_r\d+", "ashes", "Ashes 1.1.0 (fresh install)"),
    (r"ext16_r\d+", "extirpater", "Extirpater 1.6"),
    (r"ext18up_r\d+", "extirpater", "Extirpater 1.8 (in-place upgrade)"),
    (r"ext18fr_r\d+", "extirpater", "Extirpater 1.8 (fresh install)"),
]
SOURCES = [  # (label, sources.csv row, column, 'present' test)
    ("MediaStore any record (live or deleted)", "mediastore_any_bytes", "test_files_with_trace"),
    ("MediaStore live row", "mediastore_live_row", "test_files_with_trace"),
    ("MediaStore deleted record / WAL only", "mediastore_deleted_or_wal_only", "test_files_with_trace"),
    ("logcat", "logcat", "test_files_with_trace"),
    ("app private data", "app_private_data", "test_files_with_trace"),
    ("residue files in test folder", "residue_files_in_test_folder", "occurrences"),
    ("app directory inode > 4096 B", "app_max_directory_inode_bytes", "occurrences"),
    ("usagestats app events since push", "usagestats_app_events_since_push", "occurrences"),
]

CONTROLS = ("A:", "B:", "C:", "D:")

def classify(run):
    for rx, app, label in COND:
        m = re.fullmatch(rx, run)
        if m:
            return (app or m.group(1)), label
    return None, None

def rd(p):
    with open(p, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))

def num(v):
    return int(v) if str(v).strip().lstrip("-").isdigit() else 0

def collect():
    runs = []
    for c in sorted(CASES.iterdir()):
        app, label = classify(c.name)
        if not app or not (c / "analysis" / "sources.csv").exists():
            continue
        src = {r["source"]: r for r in rd(c / "analysis" / "sources.csv")}
        ws = rd(c / "analysis" / "wipe_status.csv")
        row = {"run": c.name, "app": app, "condition": label, "files": len(ws),
               "removed": sum(w["status"] == "removed" for w in ws),
               "intact": sum(w["status"].startswith("intact") for w in ws),
               "overwritten_in_place": sum(w["status"] == "overwritten in place" for w in ws)}
        for lab, key, col in SOURCES:
            v = src.get(key, {}).get(col, "")
            row[key] = num(v)
        raw_ok = c.name not in INVALID_RAW
        for lab, f, col in (("raw_pre", "rawscan_pre.csv", "markers_in_original_blocks"),
                            ("raw_post_blocks", "rawscan_post.csv", "markers_in_original_blocks"),
                            ("raw_post_fs", "rawscan_post.csv", "markers_whole_filesystem"),
                            ("raw_pre_fs", "rawscan_pre.csv", "markers_whole_filesystem")):
            p = c / "analysis" / f
            rs = rd(p) if p.exists() and raw_ok else []
            row[lab] = sum(num(r[col]) for r in rs) if rs and col in rs[0] else ""
        p = c / "analysis" / "rawscan_pre.csv"
        row["markers_written"] = sum(num(r["markers_in_original"]) for r in rd(p)) if p.exists() else ""
        runs.append(row)
    return runs

def span(vals):
    vals = [v for v in vals if v != ""]
    if not vals:
        return "n/a"
    lo, hi = min(vals), max(vals)
    return str(lo) if lo == hi else f"{lo}-{hi}"

def main():
    OUT.mkdir(exist_ok=True)
    runs = collect()
    keys = list(runs[0])
    with open(OUT / "r2_runs.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, keys); w.writeheader(); w.writerows(runs)
    rows = []
    for app in ("shredder", "ashes", "extirpater"):
        conds = [l for _, a, l in COND if a in (None, app)]
        for lab, key, col in SOURCES:
            present = lambda r: r[key] > (4096 if key == "app_max_directory_inode_bytes" else 0)
            ctl = lambda p: any(present(r) for r in runs if r["app"] == app and r["condition"][:2] in p)
            b_present, any_ctl_present = ctl(("B:",)), ctl(CONTROLS)
            row = {"app": app, "trace_source": lab}
            for cl in conds:
                rs = [r for r in runs if r["app"] == app and r["condition"] == cl]
                row[cl] = f"{span([r[key] for r in rs])} (n={len(rs)})" if rs else "not run"
            wipers = [r for r in runs if r["app"] == app and r["condition"][:2] not in CONTROLS]
            in_wiper = any(present(r) for r in wipers)
            row["wiper_specific"] = "yes" if in_wiper and not any_ctl_present else "no"
            row["specific_vs_B_only"] = "yes" if in_wiper and not b_present else "no"
            rows.append(row)
    hdr = ["app", "trace_source"] + [l for _, a, l in COND] + ["wiper_specific", "specific_vs_B_only"]
    with open(OUT / "f1_controls.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, hdr, restval=""); w.writeheader(); w.writerows(rows)
    content = []
    for _, a, cl in COND:
        for app in (("shredder", "ashes", "extirpater") if a is None else (a,)):
            rs = [r for r in runs if r["app"] == app and r["condition"] == cl]
            if not rs:
                continue
            content.append({"app": app, "condition": cl, "n": len(rs),
                            "markers_written": span([r["markers_written"] for r in rs]),
                            "pre_original_blocks": span([r["raw_pre"] for r in rs]),
                            "post_original_blocks": span([r["raw_post_blocks"] for r in rs]),
                            "post_whole_fs": span([r["raw_post_fs"] for r in rs]),
                            "runs_with_whole_fs_scan": sum(r["raw_post_fs"] != "" for r in rs),
                            "files_removed": span([r["removed"] for r in rs]),
                            "files_overwritten_in_place": span([r["overwritten_in_place"] for r in rs])})
    with open(OUT / "f2_content.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, list(content[0])); w.writeheader(); w.writerows(content)
    print(f"{len(runs)} runs -> results/r2_runs.csv, f1_controls.csv, f2_content.csv")

if __name__ == "__main__":
    main()
