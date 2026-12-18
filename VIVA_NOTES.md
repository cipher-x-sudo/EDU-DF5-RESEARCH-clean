# Viva notes (one page)

**Project:** Detecting Anti-Forensic Traces in Android File-Wiping Apps Under Database Schema Drift. Eman Sajid (242353), Muhammad Huzaifa (241110). Every number we quote comes from `results/*.csv`, `validation/results/*` or `static/static_analysis.json`; the report's tables are generated from these files by `work/mk_tex.py`.

**Q: Why only n=3?**
Each Shredder or Ashes run takes 1–2 minutes and each Extirpater run about 11, plus 11–36 minutes when we scan the whole partition, and every run changes the device state. n=3 shows whether an effect repeats; it is not enough for statistics. We therefore report all values (min–max per condition, every run in `results/r2_runs.csv`) instead of means and p-values. The pilot was n=1, and we did not reuse its results for any conclusion.

**Q: Why is Extirpater separate?**
It is a free-space eraser: it does not wipe the files you choose. It fills free space with random files in its own cache folder, then deletes them. The static analysis shows that the code of 1.6 and 1.8 is identical. We could not let it run to the end. Filling the emulator almost completely hung it once, and we had to restore a backup. So its runs are time-boxed (stopped at 600 s or at under 30 GB free; ext16_r1 used an earlier, looser rule, see `work/DECISIONS.md`), and they ran on the restored state. Its results describe a partial wipe, so we do not count it among the "file wipers".

What the partial runs showed (`results/extirpater_runs.csv`):
- Each run wrote about 30–35 GB of ~120 GB free in ~640 s.
- In 7 of 9 runs every marker was still in the original blocks. In the other 2 runs, 2 of 64 blocks of one file were overwritten.
- Its specific traces are usagestats events and an app-directory inode of 1.1–1.2 MB (from the 20,000 empty files).

One run, ext18up_r1, deviated from the protocol. The stop failed and the app kept writing for about 25 min until we force-stopped it. We kept the run and flagged it.

**Q: What is synthetic?**
- The `wipe_log → wipe_history` figure and `dfx.py selftest`. We wrote that database pair ourselves; its 0% vs 50% query success is an illustration, not a result.
- The rows in the validation databases (one per table). The schemas and the change labels are real, taken from NewPipe, Tusky and Home Assistant.
- The 8 marker files per run. The 2 "real" files per run are a real camera JPEG and a real PDF, each with one marker appended.
- The scenario person and data, which are fictional.

**Q: What does MediaStore prove, and what does it not prove?**
- It proves that a file with that name, size and dates existed and was indexed by Android.
- It was present in every condition: all four controls (no wipe, plain `rm`, file-manager delete, benign app) and every wiper. So it is OS-level evidence, not a wiper artifact.
- Its state differs: after a plain `rm` the rows stayed live; after Shredder 1.0, Ashes **and an ordinary delete in a file manager (control C)** they were deleted records, found only by a byte search of `external.db` and its WAL. So the deleted state is not a wiper trace (this changed in R3).
- It does not prove that a wiper was used, which method was used, or whether the content is gone.

**Q: Which traces are specific to the wiper?**
R3 rule: a trace counts only if it appears in a wiper run and in no run of controls A, B, C or D. These were:
- usagestats events of the app after the files were pushed (this shows the app was used, not what it did)
- Ashes 1.0.0's empty residue files with random names
- Shredder 1.6.1's files, overwritten in place and kept
- Extirpater's app directory inode of 1.1–1.2 MB

R2 also listed "MediaStore records changing from live to deleted". Control C showed that a normal file-manager delete does the same, so we dropped it.

Logcat contains every name in every condition, because the examiner's own file push writes it.

**Q: Is the content really gone?**
On this emulator, `/data` is not encrypted (`ro.crypto.state=unsupported`), so we could read the raw blocks. The positive control (pre-wipe) found every marker. After a plain delete, all markers were still in the freed blocks. After Shredder and Ashes, none were left, either in the original blocks or anywhere on the 128 GiB filesystem, in the scanned runs. On a real phone, file-based encryption would turn those freed blocks into ciphertext.

**Q: What changed between versions?**
The apps changed their storage layout, not their schemas:
- Ashes 1.0.0 → 1.1.0 removed WorkManager. After an in-place upgrade the old database stays as an orphan; after a fresh install it is absent. So the orphan comes from the upgrade path, not from the version.
- Shredder 1.6.1 is signed with a different key, so it is not an update of 1.0. It also refuses to run without a screen lock.

**Q: Does the drift detector work on real drift?**
- On 14 real Room version pairs (46 hand-labelled changes), precision and recall were both 0.913.
- All misses come from one column that was renamed and also changed type (INTEGER→TEXT), which our type-affinity gate refuses to treat as a rename.
- Changing the threshold from 0.4 to 0.8 had no effect, because every real rename was an easy case or style rename. That is a limitation, not proof of robustness.

**Q: How is integrity shown?**
- Every tar is hashed on the device and on the PC; acquisition aborts on a mismatch.
- Every extracted file is in `hashes.csv`, and all of them were re-hashed when the report was built (custody table).
- Every examiner action has a UTC time in each run's `runlog.txt`.

**Q: What went wrong, honestly?**
- The MuMu shared folder confound in the pilot runs.
- A stale block cache that invalidated one run's raw data.
- A git history rewrite that deleted local evidence, later restored and verified by hash.
- A disk-filling attempt that hung the emulator.

All four are recorded in `work/DECISIONS.md` and in the report's contamination register.
