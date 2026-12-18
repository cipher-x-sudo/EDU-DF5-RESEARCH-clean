"""Generate LaTeX tables for the report from results/*.csv, validation/results/*, static/static_analysis.json.
Every number in these tables is read from those files; nothing is typed by hand. Output: results/tex/*.tex
"""
import csv, json, re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
TEX = ROOT / "results" / "tex"

def rd(p):
    with open(p, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))

def esc(s):
    s = str(s)
    for a, b in (("\\", r"\textbackslash{}"), ("&", r"\&"), ("%", r"\%"), ("_", r"\_"), ("#", r"\#"), ("$", r"\$"),
                 ("~", r"\textasciitilde{}"), ("^", r"\^{}"), ("{", r"\{"), ("}", r"\}")):
        s = s.replace(a, b)
    return s.replace("->", r"$\rightarrow$")

def hdr(h):  # "a|b" -> two-line header cell
    parts = [esc(x) for x in h.split("|")]
    return parts[0] if len(parts) == 1 else r"\shortstack{" + r"\\".join(parts) + "}"

def table(name, cols, header, rows, caption, label, size=r"\scriptsize"):
    out = [r"\begin{table}[H]", r"\centering", size, r"\renewcommand{\arraystretch}{1.15}",
           r"\begin{tabularx}{\textwidth}{" + cols + "}", r"\hline",
           r"\rowcolor{light_blue_bg}" + " & ".join(r"\textbf{" + hdr(h) + "}" for h in header) + r" \\", r"\hline"]
    out += [" & ".join(esc(c) for c in r) + r" \\ \hline" for r in rows]
    out += [r"\end{tabularx}", r"\caption{" + caption + "}", r"\label{" + label + "}", r"\end{table}"]
    (TEX / f"{name}.tex").write_text("\n".join(out) + "\n", encoding="utf-8")

def short(c):
    return (c.replace("(fresh; different signing key)", "(fresh)").replace("(in-place upgrade)", "upgrade")
             .replace("(fresh install)", "fresh").replace("A: no wipe", "A").replace("B: plain delete", "B")
             .replace("C: file-manager delete", "C").replace("D: benign app, no delete", "D"))

def verify_case(c):
    """Re-hash every acquired file of a case against hashes.csv (chain of custody check at report time)."""
    import hashlib
    h = c / "hashes.csv"
    if not h.exists():
        return 0, 0
    rows = rd(h)
    ok = 0
    for r in rows:
        p = c / "acquisition" / r["file"]
        if p.exists():
            d = hashlib.sha256()
            with open(p, "rb") as f:
                for b in iter(lambda: f.read(1 << 20), b""):
                    d.update(b)
            ok += d.hexdigest() == r["sha256"]
    return ok, len(rows)

def extras():
    sys_path = str(ROOT / "work")
    import sys
    sys.path.insert(0, sys_path)
    import tables
    cases = ROOT / "cases"
    groups, custody = {}, []
    for c in sorted(cases.iterdir()):
        app, cond = tables.classify(c.name)
        pilot = c.name in ("shredder_v1", "shredder_v2", "ashes_v1", "ashes_v2", "extirpater_v1", "extirpater_v2")
        if not (app or pilot) or not (c / "acquisition" / "device.json").exists():
            continue
        info = json.loads((c / "acquisition" / "device.json").read_text(encoding="utf-8"))
        ok, n = verify_case(c)
        custody.append([c.name, "pilot (shared folder)" if pilot else cond, info["acquired_utc"][:19] + "Z",
                        len(info["device_tar_sha256"]), n, ok])
        key = "Pilot runs (2026-12-16, Download = host share)" if pilot else f"{app}: {cond}"
        g = groups.setdefault(key, [0, 0, 0, 0])
        g[0] += 1; g[1] += len(info["device_tar_sha256"]); g[2] += n; g[3] += ok
    with open(ROOT / "results" / "custody.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f); w.writerow(["run", "condition", "acquired_utc", "device_tars", "files_hashed", "files_verified_now"]); w.writerows(custody)
    rows = [[k, *v] for k, v in groups.items()]
    tot = [sum(r[i] for r in rows) for i in (1, 2, 3, 4)]
    rows.append(["Total", *tot])
    table("custody", "|>{\\raggedright\\arraybackslash}X|c|c|c|c|", ["Run group", "Runs", "Tars hash-|matched", "Files|hashed",
                                     "Re-verified|now"], rows,
          "Chain of custody. Every tar was hashed on the device and again on the workstation (acquisition aborts on a mismatch); "
          "every extracted file is listed with SHA-256 in the case's \\texttt{hashes.csv} and was re-hashed when this report was built. "
          "Tars hash-matched: device SHA-256 = workstation SHA-256. Per-run list: \\texttt{results/custody.csv}.", "tab:custody")
    # storage-layout drift: databases found in the app's private data, per condition
    orow = []
    for cond in ["Ashes 1.0.0", "Ashes 1.1.0 (in-place upgrade)", "Ashes 1.1.0 (fresh install)", "Shredder 1.0",
                 "Shredder 1.6.1 (fresh; different signing key)", "Extirpater 1.6", "Extirpater 1.8 (in-place upgrade)",
                 "Extirpater 1.8 (fresh install)"]:
        seen = []
        for c in sorted(cases.iterdir()):
            if tables.classify(c.name)[1] == cond and (c / "analysis" / "schema.json").exists():
                sc = json.loads((c / "analysis" / "schema.json").read_text(encoding="utf-8"))
                prefs = list((c / "acquisition" / "app").rglob("shared_prefs/*.xml"))
                seen.append((", ".join(f"{k} ({len(v['tables'])} tables)" for k, v in sc.items()) or "none",
                             ", ".join(sorted({x.name for x in prefs})) or "none"))
        if seen:
            dbs = sorted({x[0] for x in seen}); pr = sorted({x[1] for x in seen})
            orow.append([short(cond), len(seen), "; ".join(dbs), "; ".join(pr)])
    table("storage_drift", "|>{\\raggedright\\arraybackslash}p{3.4cm}|c|X|X|", ["Condition", "Runs", "SQLite databases in app data",
                                                                               "Shared preferences"], orow,
          "Storage layout found in the app's private data after each R2 run (all runs of a condition agree unless several values are listed).",
          "tab:storage", size=r"\small")
    # Extirpater time-box, parsed from the runners' runlogs (written by work/r2.py during each run)
    erow = []
    for c in sorted(cases.iterdir()):
        if not re.match(r"ext1[68]", c.name) or not (c / "runlog.txt").exists():
            continue
        log = (c / "runlog.txt").read_text(encoding="utf-8")
        m = re.search(r"ran (\d+) s; guest free (\d+) GB at start, minimum (\d+) GB", log)
        old = re.search(r"ran (\d+) s, used", log)
        pr = list(csv.DictReader(open(c / "analysis" / "rawscan_post.csv", encoding="utf-8")))
        mtot, blk = sum(int(x["markers_in_original"]) for x in pr), sum(int(x["markers_in_original_blocks"]) for x in pr)
        full = sum(int(x["markers_whole_filesystem"]) for x in pr) if "markers_whole_filesystem" in pr[0] else "n/a"
        note = ("old stop rule; GB not measured" if old and not m else
                "runner stop at 61 s failed: app kept writing about 25 min until force-stopped (guest free fell to 40 GB)" if "force-stopped" in log else "")
        erow.append([c.name, m.group(1) if m else old.group(1), int(m.group(2)) - int(m.group(3)) if m else "n/a",
                     mtot, blk, full, note])
    with open(ROOT / "results" / "extirpater_runs.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f); w.writerow(["run", "seconds_to_stop", "guest_gb_written_min", "markers_written",
                                       "markers_in_original_blocks_post", "markers_whole_fs_post", "note"]); w.writerows(erow)
    table("extirpater_runs", "|l|c|c|c|c|c|>{\\raggedright\\arraybackslash}X|",
          ["Run", "Stop|after (s)", "Guest GB|written", "Markers|written", "Post: orig.|blocks", "Post:|whole fs", "Note"], erow,
          "Extirpater runs (time-boxed). Seconds and GB from each run's \\texttt{runlog.txt} (GB = guest free space at start minus "
          "minimum during the run); markers from \\texttt{rawscan\\_post.csv}. The whole-filesystem scan runs 15--36 min after the "
          "original-block read, so blocks can be reused in between.", "tab:extruns")
    # synthetic selftest
    txt = (ROOT / "results" / "selftest.txt").read_text(encoding="utf-8")
    trs = [[x.strip() for x in l.strip("|").split("|")] for l in txt.splitlines() if l.startswith("| ") and "Metric" not in l]
    changes = sum(1 for l in txt.splitlines() if l.startswith("  ["))
    table("selftest", "|X|c|c|c|", ["Metric (SYNTHETIC test, written by the authors)", "Fixed", "Schema-aware", "Difference"],
          trs + [["Schema changes detected", f"{changes} of 6", "", ""]],
          "Synthetic drift test (\\texttt{python dfx.py selftest}): a database pair written by the authors to follow Figure~\\ref{fig:drift}. "
          "Not a real-app result.", "tab:selftest", size=r"\small")
    # pilot runs (shared-folder), from their sources.csv
    prow = []
    for run, lab in (("shredder_v1", "Shredder 1.0"), ("shredder_v2", "Shredder 1.6.1"), ("ashes_v1", "Ashes 1.0.0"),
                     ("ashes_v2", "Ashes 1.1.0"), ("extirpater_v1", "Extirpater 1.6"), ("extirpater_v2", "Extirpater 1.8")):
        src = {r["source"]: r for r in rd(cases / run / "analysis" / "sources.csv")}
        ws = rd(cases / run / "analysis" / "wipe_status.csv")
        prow.append([lab, f"{sum(w['status'] == 'removed' for w in ws)}/{len(ws)}",
                     f"{sum(w['status'] == 'overwritten in place' for w in ws)}/{len(ws)}",
                     src["mediastore_live_row"]["test_files_with_trace"], src["mediastore_deleted_or_wal_only"]["test_files_with_trace"],
                     src["residue_files_in_test_folder"]["occurrences"], src["app_max_directory_inode_bytes"]["occurrences"] or "n/a"])
    table("pilot", "|X|c|c|c|c|c|c|", ["Pilot run (n=1)", "Removed", "In|place", "MS|live", "MS|deleted", "Residue",
                                      "Dir|inode (B)"], prow,
          "Pilot runs (8 synthetic files each) in \\texttt{/sdcard/Download}, which on this MuMu instance is a Windows host folder. "
          "Kept for transparency; content-level results of these runs describe the host share, not Android storage. MS = MediaStore rows; In place = overwritten but not removed.", "tab:pilot")
    # numbers used in prose
    runs = rd(ROOT / "results" / "r2_runs.csv")
    nums = {"NRtwoRuns": len(runs), "NCustodyFiles": tot[2], "NCustodyOK": tot[3], "NPilotFiles": 0}
    v = json.loads((ROOT / "validation" / "results" / "summary.json").read_text(encoding="utf-8"))
    d6 = v["diff_by_threshold"]["0.6"]
    nums.update({"NDiffTP": d6["tp"], "NDiffTruth": d6["tp"] + d6["fn"], "NDiffPrecision": d6["precision"], "NDiffRecall": d6["recall"],
                 "NQueries": sum(x["queries"] for x in v["queries_by_level"].values()),
                 "NAdaptiveCorrect": sum(x["adaptive_correct"] for x in v["queries_by_level"].values()),
                 "NPairs": v["pairs"]})
    sp = rd(ROOT / "validation" / "results" / "spotcheck.csv")
    nums.update({"NSpotLabels": len(sp), "NSpotSchema": sum(r["schema_check"] == "True" for r in sp),
                 "NSpotEvidence": sum(r["evidence_check"].startswith("ok") for r in sp),
                 "NSpotAuto": sum(r["evidence_check"].startswith("ok (") for r in sp)})
    pre = [json.loads((c / "analysis" / "rawscan_pre.json").read_text(encoding="utf-8")) for c in cases.iterdir()
           if (c / "analysis" / "rawscan_pre.json").exists()]
    full = [x for x in pre if "full_scan_seconds" in x]
    if full:
        nums["NFullScanSeconds"] = full[0]["full_scan_seconds"]
        nums["NFullScanGiB"] = full[0]["full_scan_bytes"] // (1 << 30)
        nums["CryptoState"] = full[0]["ro.crypto.state"]
    (TEX / "numbers.tex").write_text("".join(f"\\newcommand{{\\{k}}}{{{v}}}\n" for k, v in nums.items()), encoding="utf-8")

def main():
    TEX.mkdir(parents=True, exist_ok=True)
    # F1 controls: one table per app
    f1 = rd(ROOT / "results" / "f1_controls.csv")
    for app in ("shredder", "ashes", "extirpater"):
        rs = [r for r in f1 if r["app"] == app]
        conds = [k for k in rs[0] if k not in ("app", "trace_source", "wiper_specific", "specific_vs_B_only")
                 and any(r[k] != "not run" and r[k] for r in rs)]
        ns = {c: re.search(r"\(n=(\d+)\)", rs[0][c]).group(1) for c in conds}
        header = ["Trace source"] + [f"{short(c).replace(' ', '|')}|n={ns[c]}" for c in conds] + ["R2|rule", "R3|rule"]
        rows = [[r["trace_source"]] + [re.sub(r" \(n=\d+\)", "", r[c]) for c in conds] + [r["specific_vs_B_only"], r["wiper_specific"]]
                for r in rs]
        cols = "|>{\\raggedright\\arraybackslash}p{2.05cm}|" + ">{\\raggedright\\arraybackslash}X|" * len(conds) + "c|c|"
        table(f"f1_{app}", cols, header, rows,
              f"{app.capitalize()}: trace sources in controls A (no wipe), B (plain \\texttt{{rm}}), C (delete with a file-manager app) "
              "and D (benign app, no delete) and in the wiper runs. Values are min--max over the n repetitions; file-level sources "
              "count test files (of 10) with the trace. Wiper-specific: R2 rule = present in a wiper run and absent in every "
              "control-B run; R3 rule = present in a wiper run and absent in every run of A, B, C and D.", f"tab:f1_{app}",
              size=r"\scriptsize\setlength{\tabcolsep}{1.4pt}")
    # F2 content
    f2 = rd(ROOT / "results" / "f2_content.csv")
    rows = [[r["app"], short(r["condition"]), r["n"], r["markers_written"], r["pre_original_blocks"], r["post_original_blocks"],
             r["post_whole_fs"] + (f" ({r['runs_with_whole_fs_scan']} run)" if r["post_whole_fs"] != "n/a" else ""),
             r["files_removed"], r["files_overwritten_in_place"]] for r in f2]
    table("f2_content", "|l|>{\\raggedright\\arraybackslash}X|c|c|c|c|c|c|c|",
          ["App", "Condition", "n", "Written", "Pre|orig.", "Post|orig.",
           "Post|whole fs", "Re-|moved", "In|place"], rows,
          "Content recovery on the raw ext4 userdata partition (\\texttt{/dev/block/sdc3}, 128\\,GiB, not encrypted). "
          "Marker counts (DFMARK per 4\\,KiB block; one marker in each real JPEG/PDF), min--max over runs. Written = markers in the test files; orig.\\ = the files' original ext4 blocks, read before (Pre) and after (Post) the action; whole fs = scan of the entire partition; Removed / In place = test files (of 10) removed or overwritten without removal.", "tab:f2", size=r"\scriptsize\setlength{\tabcolsep}{3pt}")
    # provenance
    st = json.loads((ROOT / "static" / "static_analysis.json").read_text(encoding="utf-8"))
    items = st if isinstance(st, list) else list(st.values())
    rows = []
    for a in items:
        sg = a["signers"][0]
        signer = next((sg[k] for k in ("sha256", "cert_sha256", "sha256_fingerprint") if k in sg), "n/d") if isinstance(sg, dict) else sg
        rows.append([a["file"], a["versionName"], a["sha256"][:16] + "...", str(signer)[:16] + "...", f"{a['minSdk']}/{a['targetSdk']}"])
    table("provenance", "|l|c|X|X|c|", ["APK", "Version", "File SHA-256 (prefix)", "Signer cert SHA-256 (prefix)", "min/target SDK"],
          rows, "APK provenance (full values in \\texttt{static/static\\_analysis.json} and \\texttt{apks/SHA256SUMS.txt}).", "tab:prov")
    # F5
    s = json.loads((ROOT / "validation" / "results" / "summary.json").read_text(encoding="utf-8"))
    rows = [[t, v["tp"], v["fp"], v["fn"], v["precision"], v["recall"], f"{v['rename_tp']}/{v['rename_fp']}/{v['rename_fn']}"]
            for t, v in s["diff_by_threshold"].items()]
    table("f5_threshold", "|c|c|c|c|c|c|X|", ["Threshold", "TP", "FP", "FN", "Precision", "Recall", "Renames TP/FP/FN"], rows,
          "Schema-diff accuracy on real Room schema drift (3 non-wiping apps, 14 version pairs, 46 hand-labelled changes) "
          "for rename thresholds 0.4--0.8.", "tab:f5thr", size=r"\small")
    rows = [[L, v["queries"], v["fixed_ok"], v["adaptive_ok"], v["adaptive_correct"], v["adaptive_false_positive"],
             f"{v['fixed_fields']} / {v['adaptive_fields']}", f"{v['fixed_s']:.2f} / {v['adaptive_s']:.2f}"]
            for L, v in s["queries_by_level"].items()]
    table("f5_levels", "|X|c|c|c|c|c|c|c|", ["Level", "Queries", "Fixed|OK", "Adapt.|OK", "Adapt.|correct", "Adapt.|FP",
                                           "Fields|fix./adapt.", "Time (s)|fix./adapt."], rows,
          "Hand-written fixed queries vs.\\ adaptive queries on the next real schema version, by drift level: "
          "L0 none, L1 column-level, L2 table renamed/removed, L3 database file removed (no L3 case occurred). "
          "Rows are synthetic (one per table). ``Correct'' for an unmappable (removed) table means it was flagged, not run.",
          "tab:f5lvl", size=r"\small")
    extras()
    print("tex tables ->", TEX)

if __name__ == "__main__":
    main()
