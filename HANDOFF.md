# Handoff: Anti-Forensic Trace Detection in Android File-Wiping Apps Under Schema Drift

Folder: `E:\DF`. This is a university Digital Forensics course project (Air University, BS Cyber Security, Fall 2026).
Your job: **analyse the experiment results and the report.** Everything below was done and checked on 2026-12-16.

## 1. Project in one paragraph
Base paper: Oh et al. 2026 (J. Forensic Sciences 71(1)), which analysed the artifacts left by Android file-wiping apps. Supporting paper: Azahari et al. 2026 (FSI: Digital Investigation 56), which showed that app updates change SQLite schemas and break fixed forensic queries. Novel contribution: a *schema-drift-aware* framework that (a) detects traces of wiped files and (b) adapts forensic SQL queries when an app update changes the database schema. Six runs were done: 3 open-source wiping apps, each in an old and an updated version.

## 2. Files
| Path | What it is |
|---|---|
| `Project_Report.tex` | Main report (LaTeX). Section 5, "Evaluation and Results", holds the real results. **Never compiled** because no LaTeX is installed here, so compile it in Overleaf/MiKTeX. |
| `Project_Report.pdf` | **Old** PDF of the proposal, built before the results were added. |
| `dfx.py` | The whole framework, stdlib Python only (single file). `python dfx.py -h` shows the usage. `python dfx.py selftest` runs an offline test that passes. |
| `apks/` | 6 APKs + `SHA256SUMS.txt` |
| `cases/<run>/` | One folder per run (see section 4) |
| `diffs/<old>__<new>.json` | Schema diff for each app |
| `work/ui.py` | Helper used only to drive the emulator UI over adb during the experiments. It is not part of the framework. |

### dfx.py commands (pipeline order)
`testfiles RUN` → (wipe in the app) → `acquire RUN PKG` → `traces RUN` → `schema RUN` → `genqueries RUN` → `diff OLD NEW` → `query RUN --queries Q --diff D` → `report RUN`
- `testfiles`: pushes 8 files (2 each of jpg/pdf/doc/txt, 32–256 KB, random content, with a marker `DFMARK-<run>-<id>-` at the start of every 4 KB block) to `/sdcard/Download/DF_Test`. The hashes are stored in `manifest.csv` and verified on the device.
- `acquire [--full]`: as root, makes on-device tars of `/data/data/PKG` + `/data/user_de/0/PKG`, all of `/storage/emulated/0`, and the MediaStore DB folder. It checks the tar SHA-256 on the device against the PC copy, extracts the files, and saves logcat, `dumpsys package`, `dumpsys usagestats`, `device.json` and `hashes.csv`. Later runs also save `app_listing.txt` (`ls -laR`, which keeps directory sizes).
- `traces`: works out the wipe outcome per file (removed / intact / overwritten in place, with % of original 4 KB blocks left and the overwrite pattern). It lists "residue" (unknown files left in the test folder). It also runs a **raw byte search** (UTF-8 + UTF-16LE) for file names and markers across all evidence, so it finds deleted SQLite records and WAL contents too.
- `diff`: matches renamed tables and columns heuristically (name similarity + column overlap + SQLite type affinity, threshold 0.6, greedy one-to-one).
- `query`: runs each stored query in two modes. "fixed" runs it as written. "adaptive" rewrites it from the diff: renamed table/columns are mapped, removed columns are dropped and flagged, added columns are appended, and a removed table is marked "unmappable".

## 3. Lab setup
- MuMu Player emulator, x86_64, presenting as Samsung SM-A5560, Android 15 / API 35, patch 2025-05-05, user build.
- Root came from `adb root` (adbd running as root; no `su`). ADB serial `127.0.0.1:16384`.
- MuMu has no snapshots. Instead, every run used unique file names (`DF_<run>_...`) and the test folder was emptied between runs.

## 4. Apps and runs
| Run folder | App / version | Source | Package |
|---|---|---|---|
| `shredder_v1` | Shredder 1.0 | GitHub releases (viruchith/AndroidShredder, MIT) | `com.viruchith.shredder` |
| `shredder_v2` | Shredder 1.6.1 | same | same |
| `ashes_v1` | Ashes 1.0.0 | GitHub releases (norypt-website/Ashes) | `com.norypt.ashes` |
| `ashes_v2` | Ashes 1.1.0 (in-place update over 1.0.0) | same | same |
| `extirpater_v1` | Extirpater 1.6 | F-Droid (Divested Computing) | `us.spotco.extirpater` |
| `extirpater_v2` | Extirpater 1.8 (in-place update) | F-Droid | same |

Per run: `manifest.csv`, `testfiles/`, `acquisition/`, `hashes.csv`, `analysis/{wipe_status.csv, residue.csv, traces.csv, schema.json, report.md}`. `ashes_v2` also has `analysis/queries/`.

## 5. Results (measured)
| Run | Outcome | Main trace | Files traced |
|---|---|---|---|
| Shredder 1.0 | 8/8 removed | MediaStore `files` table still has **live rows** (name, size, date_added) for all 8 | 8/8 |
| Shredder 1.6.1 | 0/8 removed: default "3-pass, in-place" mode, content 100% overwritten with random data (0% original blocks), **files kept with original names/sizes** | the files themselves + MediaStore | 8/8 |
| Ashes 1.0.0 | Original names gone, but 8 **zero-byte files with random 32-char names** left in the folder (the app's UI said "overwritten but could not be deleted") | residue + MediaStore WAL (live rows removed) | 8/8 |
| Ashes 1.1.0 | 8/8 removed cleanly, no residue | names only in deleted MediaStore records (`external.db` free pages + WAL) | 8/8 |
| Extirpater 1.6 / 1.8 | Free-space eraser only. Test files were deleted first with a shell `rm` by the examiner, then Extirpater ran ~20 s and was stopped | app `cache/` directory inode inflated to 1,130,496 / 1,196,032 bytes (normally 4096), showing mass file creation/deletion | 8/8 |

- Integrity: in every run, all acquired files matched `hashes.csv`, and the device-side tar hash equalled the PC-side hash.
- Execution evidence: `usagestats.txt` and `package.txt` (firstInstallTime/lastUpdateTime/versionName) in every run.

### Schema drift found (real apps)
- **Shredder**: neither version created a DB or prefs file during the runs. 1.6.1's code references SharedPreferences. 1.6.1 is **signed with a different key**, so `install -r` over 1.0 fails and it had to be uninstalled and installed fresh. 1.6.1 also refuses to run without a device screen lock; a temporary test PIN was set for that run and removed afterwards.
- **Ashes**: 1.0.0 contains WorkManager's Room DB `no_backup/androidx.work.workdb` (9 tables, all empty after a file shred). The 1.1.0 APK has no CREATE TABLE strings and no Room. After the in-place update the old DB **stays behind as an orphan**, so the diff shows 0 changes.
- **Extirpater**: no storage in either version.
- Conclusion: in these apps, drift happened at the **storage-architecture level** (DB/prefs added, removed or orphaned), **not column level**.

### Fixed vs schema-aware queries
- Controlled drift test (`selftest`, follows the report's Figure "wipe_log → wipe_history"): fixed 0% success, 0 rows / 0 fields. Adaptive 50% success (1 of 2 queries; the second targets a removed table and is flagged unmappable), 1 row / 5 fields including the new `algorithm` column. Diff detected 6/6 changes.
- Real Ashes 1.0.0 → 1.1.0 (3 auto-generated queries): 100% vs 100%, 1 row each, so there was no difference.

## 6. Caveats an analyst must keep in mind
1. **Logcat traces are examiner-caused.** They are MediaProvider "Failed to update quota type" lines logged when `testfiles` pushed the files, not wiper activity. Count logcat hits as "system logged file creation", never as a wiper artifact.
2. **Extirpater MediaStore rows come from the examiner's `rm`**, not from Extirpater. Its fill was stopped after 20 s; a full run would write about 130 GB to the host disk.
3. Fake test files: the jpg/pdf/doc have valid headers/footers but random bodies, so they are not decodable images or documents. This means no thumbnails were generated, so the thumbnail-cache trace class was not tested.
4. No physical imaging or carving (PhotoRec/Scalpel) was done. The data partition is 126 GB. "Recovery" here means trace/name recovery, not content recovery.
5. Every wipe was run once per version (n=1). The methods chosen were Ashes 1-Pass and the Shredder defaults; the other wipe standards were not tested.
6. The adaptive-query advantage is shown only on the synthetic case. Real-app drift did not exercise column mapping.
7. Rename detection is a heuristic, so false matches are possible. "Schema-change detection accuracy" on real apps is trivially 100% because there were 0 changes.
8. Ashes 1.0.0 was first tried with files selected from the picker's "Recent" view (read-only URIs, "cannot shred"). It was then redone via the device-storage root, which worked.
9. The selection in `ashes_v1` held 16 entries (8 old read-only + 8 writable), and only the 8 writable ones were shredded.
10. The APKs are small open-source projects (26 and 5 GitHub stars). They were run only inside the emulator.

## 7. Suggested analysis questions
- Is the "MediaStore as the most reliable trace source" conclusion strong enough with n=1 per version? What extra runs would make it stronger?
- Do the measured results really support Research Questions 1–5 (in the report's Section 1)? Where is the support weak?
- Is calling storage-architecture drift (orphaned DB, new prefs, signing-key change) "schema drift" defensible against Azahari et al.'s definition?
- Check `Project_Report.tex` Section 5 against the numbers in `cases/*/analysis/*.csv` for any mismatch.
- Which `dfx.py` heuristics (rename threshold 0.6, the TRACE_HINT regex in `genqueries`, epoch range detection) could bias the results?
- Is anything missing for the viva (chain of custody, examiner contamination, reproducibility)?

## 8. Realistic case scenario (added after the 6 runs)
- `scenario/SCENARIO.md`: a fictional suspect "Faraz Ahmed" leaks tender bids. The device was filled with a year of data: 148 contacts, 1,614 SMS, 1,003 calls, ~300 photos with EXIF/GPS, 11 videos, documents, browser history, ~40 apps, and social apps logged in by the user. `scenario/ground_truth.json` lists everything that was planted, with SHA-256 hashes and a `contamination_and_limits` list.
- `scenario/WIPE_FINDINGS.md`: 6 sensitive files were wiped with Ashes 1.1.0 on 2026-12-16 05:23 PKT. Runs `cases/scenario_wipe` (default acquire) and `cases/scenario_full` (`acquire --full`, every app's data) both traced 6/6 names. Sources were MediaStore, logcat (the wipe time) and the Fossify Gallery DB (the last one only with `--full`).
- `scenario/screens/`: phone screenshots of the wipe, plus terminal shots rendered from real command output.
- Generators: `work/populate.py`, `work/populate_more.py`. Helpers: `work/termshot.py`, `work/traces_summary.py`, `work/mediastore_check.py`.
- Social-app contents (WhatsApp, Facebook etc.) were created by the user and are **not** in the ground truth. A personal Google account was signed in on the device: its calendar synced 139 "Holidays in Bangladesh" events.

## 9. Current device state
Filled scenario device (about 6 GB), after the scenario wipe. The 6 sensitive files are gone, and everything else in `ground_truth.json` is still present. A MuMu backup of the **pre-wipe** state was taken by the user. ADB loses root and connection when MuMu restarts: run `adb connect 127.0.0.1:16384`, then `adb root`.
