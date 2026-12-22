# Detecting Anti-Forensic Traces in Android File-Wiping Apps Under Database Schema Drift

Digital Forensics course project, Air University (BS Cyber Security, Fall 2026).
Eman Sajid (242353), Muhammad Huzaifa (241110). Instructor: Ms. Maila.

## What the project is
Android file-wiping apps are an anti-forensic tool. Two papers frame the project:
- Oh et al. 2026 (J. Forensic Sci. 71(1)) found that wiping apps still leave traces.
- Azahari et al. 2026 (FSI: Digital Investigation 56) showed that app updates change SQLite schemas and break fixed forensic queries.

`dfx.py` is a single-file Python framework (standard library only). For each test run it:
1. pushes marked test files and records where their blocks are on the disk;
2. reads the raw ext4 partition before and after the wipe to see whether the content survived;
3. acquires app data, the MediaStore database, logcat and usagestats, and hashes everything with SHA-256;
4. searches these sources for traces of the deleted files;
5. diffs SQLite schemas between app versions and rewrites fixed queries for the new schema.

The experiment (R2 and R3) wipes files with Shredder, Ashes and Extirpater. Each wipe is compared with four controls:
- A: no wipe;
- B: plain `rm`;
- C: delete in a file-manager app;
- D: a benign app runs, nothing is deleted.

Every condition was run 3 times on a MuMu Android 15 emulator.

## Main results (all numbers come from `results/*.csv`; see `Project_Report.pdf`)
- **Content.** Shredder 1.0/1.6.1 and Ashes 1.0.0/1.1.0 left no marker of the content, either in the original blocks or (in the scanned runs) anywhere on the partition. A plain or file-manager delete left all of it. A time-boxed Extirpater run (about a quarter of the free space written) left almost all of it.
- **File names stay recoverable in every condition**, but only from OS-level sources (MediaStore, plus logcat lines caused by the examiner) that the controls produce too.
- **Deleted MediaStore records are not a wiper trace.** A normal file-manager delete (control C) produces them too. R2 had counted them as wiper-specific; R3 corrected this.
- **Wiper-specific traces** (absent in every run of A–D):
  - usagestats events of the wiper app;
  - Ashes 1.0.0 residue files;
  - Shredder 1.6.1 files overwritten in place but kept;
  - Extirpater's inflated app-directory inode.
- **Version changes are storage-layout drift, not schema drift.** The Ashes orphan database comes from the in-place upgrade path. Shredder 1.6.1 has a different signing key from 1.0.
- **Drift detector on real Room drift** (NewPipe, Tusky, Home Assistant; 14 version pairs, 46 labelled changes): precision 0.913 and recall 0.913. The labels were written by a separate AI agent and checked by script (`validation/room/README.md`).
- The self-test (`dfx.py selftest`) uses a **synthetic** database pair written by the authors. It is an illustration only.

## Folder map
| Path | Contents |
|---|---|
| `dfx.py` | The framework (tagged `dfx-r2-freeze` before the F5 evaluation) |
| `Project_Report.tex` / `.pdf` | The report (built from `work/preamble.tex` + `work/body.tex` + generated tables) |
| `Slides.tex` / `.pdf`, `VIVA_NOTES.md` | Presentation and viva notes |
| `cases/<run>/` | Per run: `manifest.csv` (test files, inodes, extents), `hashes.csv`, `runlog.txt` (UTC examiner log), `testfiles/`, `analysis/` (traces, sources, raw scans). **No `acquisition/`** (see below) |
| `results/` | Generated tables: `r2_runs.csv`, `f1_controls.csv`, `f2_content.csv`, `extirpater_runs.csv`, `custody.csv`, and `tex/`; `screens/` = screenshots (terminal output of real runs; phone shots of the demo run `demo_ctlC`, not counted in tables) |
| `validation/` | Real Room schema drift (`room/`), evaluation results (`results/`), spot-check of the labels |
| `static/` | APK provenance and static analysis of the six wiper APKs |
| `apks/` | The six wiper APKs with SHA-256 |
| `scenario/` | Fictional case scenario: story, ground truth, findings, screenshots |
| `work/` | Runners (`r2.py`, `batch.sh`), table builders, UI driver, `DECISIONS.md` (decisions and incident log), run logs |
| `R2_CHANGED_FILES.sha256` | SHA-256 of every file added or changed since R1, as committed (verifies on a fresh clone) |

## How to run
Needs Python 3, `adb`, and a rooted Android device or emulator (`adb root`).
```
python dfx.py selftest                          # offline, synthetic; no device needed
python dfx.py testfiles RUN --real              # push 8 marked files + 1 real JPEG + 1 real PDF
python dfx.py rawscan RUN --label pre [--full]  # read the files' blocks (and, with --full, the whole partition)
#   ... wipe the files with the app ...
python dfx.py rawscan RUN --label post [--full]
python dfx.py acquire RUN PKG --sdcard Documents/DF_Test [--full]
python dfx.py traces RUN && python dfx.py sources RUN && python dfx.py schema RUN
python dfx.py diff OLD_RUN NEW_RUN [--threshold 0.6]
python dfx.py query RUN --queries Q.json --diff D.json
```
One full run, including the UI-driven wipe, is: `python work/r2.py RUN ACTION PKG`. ACTION is one of `none`, `rm`, `fm`, `benign`, `shredder`, `ashes` or `extirpater`. Several runs go through `bash work/batch.sh "STEPS"`.

## Rebuilding the report tables
```
python work/tables.py              # cases/*/analysis -> results/*.csv
python work/mk_tex.py              # results/*.csv -> results/tex/*.tex (+ re-hashes every case file -> results/custody.csv)
python work/eval_drift.py          # F5 evaluation -> validation/results/
python work/spotcheck_truth.py     # checks the 46 F5 labels -> validation/results/spotcheck.csv
```
Then compile `Project_Report.tex` twice with pdflatex. Use `-output-directory=work/texbuild`, running from the repo root.

## What is NOT in the repository, and why
- **Raw acquisitions** (`cases/*/acquisition/`, all `*.tar`, scenario file listings) are not here. The emulator is signed in with spare personal accounts of a team member (Google, Facebook, Messenger, Instagram, WhatsApp, TikTok), so the acquired app data can hold their private data and session tokens. These files stay on the team's machine. Their SHA-256 values are in each case's `hashes.csv` and were re-verified for the report (`results/custody.csv`).
- Bulk photos and videos used to fill the scenario device (`work/device_fill_more/DCIM`) are not here; `scenario/ground_truth.json` lists their hashes.
- Everyday app APKs are not here; `apks/daily/SHA256SUMS.txt` lists them.
- The source clones used for validation (`validation/_src/`) are not here; `validation/room/SOURCES.md` pins the commits.
- An early commit (`663a02c`) that contained acquisitions of pre-login runs was removed from the history. It may still be fetchable from GitHub by its hash until GitHub purges it.
