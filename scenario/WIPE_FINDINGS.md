# Scenario wipe: what happened and what survived

**Action:** On 2026-12-16 at 05:23 PKT (device clock), Faraz's 6 sensitive files were shredded with **Ashes 1.1.0** using the 1-Pass method (random data, verified, then deleted). Files were chosen through the Android file picker from 4 folders. The device clock was not changed.
**Acquisition:** `python dfx.py acquire scenario_wipe com.norypt.ashes` collected 648 files (the full sdcard, the Ashes app data and the MediaStore DB). Every file matched its hash, both on the device and on the PC.
**Screenshots:** `scenario/screens/01–07` show the wipe steps on the phone; `term_01–12` show the terminal commands with their real output. They are rendered from the actual command output by `work/termshot.py`, not captured from a window.

## Result per wiped file
| Wiped file | On disk | MediaStore live row | Name in deleted MediaStore data (DB/WAL) | Logcat | Other |
|---|---|---|---|---|---|
| Q4_Tender_Bids_FINAL.xlsx | gone | no | yes | yes | |
| Client_Contacts_2026.xlsx | gone | no | yes | yes | |
| apex_notes.txt | gone | no | yes | yes | |
| Bid_Summary_K.pdf | gone | no | yes | yes | |
| 20261118_172200.jpg (bid-sheet photo) | gone | no | yes | yes | **Fossify Gallery `gallery.db-wal`** |
| Screenshot_20261121_203300.png (bank transfer) | gone | no | yes | yes | **Fossify Gallery `gallery.db-wal`** |

**6 of 6 wiped files can still be named by the examiner.** The content is gone: the 1-pass overwrite was verified, and Ashes left no residue files.

## Key timeline evidence
- Logcat at `05:23:21`: `ModernMediaScanner: Failed to visit …/Q4_Tender_Bids_FINAL.xlsx: NoSuchFileException`, with the same line for the other files. This pins the time of deletion.
- Logcat entries at `05:16` come from the media rescan after the emulator restarted (backup). They are **not** from the wipe.
- Browser history (4 Dec, 21:31–21:47) shows searches for permanent deletion and file shredders, plus a visit to the Ashes GitHub page. This shows **intent** to wipe.
- SMS from "K 2" on 4 Dec ("koi shredder app use karo") and the note "audit se pehle phone clean karna" were **not** wiped. Neither were the bank SMS (PKR 125,000), the call log or the calendar entry "Meet K". The storyline can still be fully rebuilt without the deleted files.

## Compared with ground truth
- Every item listed in `ground_truth.json → sensitive_items` was deleted, and every one of them is traced.
- None of the non-sensitive files were touched. The Confidential folder is now empty.
- The ground truth gave a trace source the first acquisition did not cover: **Fossify Gallery's database**. The default `dfx.py acquire` collects only the wiper app, the sdcard and MediaStore, so in run `scenario_wipe` this hit came only from a device-wide `grep` (`term_07`).
- **Fixed:** `dfx.py acquire --full` now also collects `/data/data` and `/data/user_de/0` for every app. Run `cases/scenario_full` used it: 10,849 files (`alldata.tar` is 1.4 GB), 48 trace hits, 6/6 traced. It found the Gallery DB hits on its own (photo: 14, screenshot: 12), alongside MediaStore and logcat (`term_11`, `term_12`).
- 71 files from the Facebook, Instagram and TikTok caches could not be extracted on Windows because their paths are longer than 260 characters. They are listed in `extract_skipped.txt` and remain inside the hashed `alldata.tar`, but the raw byte search did not scan them.

## Limits
- Wipe time is 16 Dec, not 5 Dec as in the story, because the device clock was left unchanged.
- The MediaStore live rows were removed because Ashes deletes through the Storage Access Framework. In the earlier experiments, Shredder 1.0 left live rows.
- Only Ashes was used, so the 2 other wipers were not run on the scenario.
