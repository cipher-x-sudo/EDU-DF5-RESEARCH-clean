# Static analysis of six Android file-wiper APKs

Tool: androguard 4.1.4 (pure Python, installed in `E:\DF\work\pylib_ag`), Python 3.14. The APKs were parsed as data and never run.
Reproduce: `python -I E:\DF\static\run_static.py` writes `static_analysis.json` and the decompiled evidence methods in `decompiled\<apk>\`. To decompile one class, method or string reference ad hoc: `python -I E:\DF\static\find_str.py <apk-stem> "C:Lcls;" | "M:Lcls;->name" | <regex>`.
Shredder and Ashes are R8-obfuscated. A name such as `Lkc1;` is valid only for the build it is listed under.

## Provenance

All six SHA-256 hashes were recomputed and match `E:\DF\apks\SHA256SUMS.txt`.

| App (source) | Version (code) | File SHA-256 | Signer cert SHA-256 | Subject DN | Schemes | min/target SDK |
|---|---|---|---|---|---|---|
| Shredder `com.viruchith.shredder` (github.com/viruchith/AndroidShredder) | 1.0 (1) | a23b742803fa98dc821299c81bebc6cf4f7ec70ca10095820a4faa8b14f34eb4 | b9b68add7d13af187a5155a8a43f69c2c2cd7d8436d5e54d5f509b9f8ae66a27 | CN=Viruchith Ganesan (serial 1) | v2 | 24/36 |
| Shredder | 1.6.1 (8) | 4a802affe6f5f75f777ab037b21710dc79ef961a3b7ce4cb13268aa83c59273e | **039902dd52c00cf7107ee1419cb2c5a78cd6a10b0a0813edc9b4e4cd99e24896** | CN=Viruchith Ganesan, OU=Development, O=Viruchith, L=Salem, ST=Tamil Nadu, C=IN | v2 | 24/36 |
| Ashes `com.norypt.ashes` (github.com/norypt-website/Ashes) | 1.0.0 (1) | 7c872dab5baf7704e321d19c5f115f53e8667b1de4f58ea64a8d8ab70b318757 | 3e14eef38743db8fcaf09d4e2644e6e0394c8dd230c2ee92f529874fbd897f92 | CN=Ashes, O=Norypt | v2 | 26/36 |
| Ashes | 1.1.0 (2) | 1bd0fdddbf76b4b553128d108a30fa48f577b130beb55c3af5bb3e853ff76e3e | 3e14eef3…7f92 (same) | same | v2 | 26/36 |
| Extirpater `us.spotco.extirpater` (F-Droid) | 1.6 (33) | 756f04dcacbd495d91b94181e3af63a761b08287755bed6efd2fef5d97698a3d | 27db3076ed1fa9a1c50d6aa8cb47fd429ec76fe65a14783998292c9d12331674 | CN=FDroid, OU=FDroid, O=fdroid.org, L=ORG, ST=ORG, C=UK | v1+v2+v3 | 14/32 |
| Extirpater | 1.8 (35) | ba8dcd0566affda61b7ad94cb7f1f2b1c0cbff2cb78bd2fd042b6a0e3858406e | 27db3076…1674 (same) | same | v1+v2+v3 | 14/32 |

The two Shredder versions are signed with **different certificates**, so Android will not install 1.6.1 as an update over 1.0. The full permission lists are in the JSON (`permissions`).

## Shredder (com.viruchith.shredder)

**Permissions (both versions):** MANAGE_EXTERNAL_STORAGE, READ/WRITE_EXTERNAL_STORAGE, FOREGROUND_SERVICE(+_DATA_SYNC), USE_BIOMETRIC, USE_FINGERPRINT. Version 1.6.1 adds WAKE_LOCK and POST_NOTIFICATIONS.
**Device admin:** `res/sW.xml` declares `<wipe-data/>`, used by `ShredderDeviceAdminReceiver`.

**v1.0 file shred**, in `Lkc1;->f(Ljava/io/File;)V`:
- Opens the file with `RandomAccessFile(f,"rw")`.
- Runs 3 fixed passes through `Lkc1;->e(RandomAccessFile; J [B)V`, writing 1 MiB chunks: SecureRandom, then repeating 0xAA 0x55, then SecureRandom.
- Calls `getFD().sync()` after each pass.
- `renameTo` a random 16-character name, then `setLength(0)`, then `File.delete()` (falls back to `deleteOnExit`).
- There is no choice of algorithm.

**v1.0 "full wipe"**, reached through the `ShredderService` extra `fullWipe`, in `Lo2;->run()` case 11:
- Writes a single file, `/sdcard/wipe_free_space_<ms>.tmp`, with SecureRandom data until IOException. There is no fsync.
- Deletes that file.
- Calls `DevicePolicyManager.wipeData(0)`, which is a **factory reset**.

**v1.6.1 file shred**, in `Lgk1;->v(File; Lck1; Z)V`, with a SAF variant in `Lgk1;->w`:
- Passes come from a selectable algorithm:

| Algorithm (class) | Passes |
|---|---|
| Fast 1-pass (`Lyj1;`) | random |
| Standard 3-pass (`Lbk1;`, the default in `Lgk1;-><clinit>`) | random, 0xAA/0x55, random |
| DoD 5220.22-M 7-pass (`Lxj1;`) | 00, FF, random, 96, 00, FF, random |
| Schneier 7-pass (`Lak1;`) | 00, FF, 5× random |
| Gutmann 35-pass (`Lzj1;`) | 35 passes |

- Pass data comes from `Lgk1;->i`, which uses `SecureRandom.nextBytes` or `Arrays.fill`.
- Calls `getFD().sync()` (or `ParcelFileDescriptor…sync()`) after each pass.
- Renames the file with `renameTo` or `DocumentsContract.renameDocument`, then `setLength(0)`.
- Deletion only happens when the pref `delete_after_shred` is set. It uses `File.delete` or `DocumentsContract.deleteDocument`.

**v1.6.1 free-space wipe**, in `Lek1;->run()`:
- Writes `wipe_<n>.bin` files into `getExternalCacheDir()/<session>/`, or into `<volume>/.shredder_wipe_cache`, or into the SAF directory `.shredder_wipe_<id>`.
- Uses 1 MiB chunks of the selected algorithm's first pass, with a sync.
- Cleans up with `Lgk1;->e` and `Lgk1;->u`: rename, truncate, sync, delete.
- The nuclear wipe from 1.0 (wipe_free_space_*.tmp followed by `wipeData(0)`) is still present, in `Lq2;->run()`.

**Storage APIs:**
- v1.0: All-files access only (`MANAGE_APP_ALL_FILES_ACCESS_PERMISSION`).
- v1.6.1: adds `ACTION_OPEN_DOCUMENT_TREE` (SAF) and `requestLegacyExternalStorage="true"`.

**Persistence:**
- v1.0: none found.
- v1.6.1: SharedPreferences `shredder_prefs` (`Lhk1;`) with keys `selected_algorithm`, `delete_after_shred` and `allow_high_risk_override`. There is also a DEX string `shredder_auth_gate_key`; its purpose is not determined.
- Both versions keep the activity log in memory only (the last 200 lines, in `Lkc1;->a` / `Lgk1;->a`).
- Neither version uses SQLite, Room, WorkManager or DataStore.

## Ashes (com.norypt.ashes)

**Permissions:** no storage permissions. Both versions request FOREGROUND_SERVICE(+_DATA_SYNC), WAKE_LOCK, RECEIVE_BOOT_COMPLETED and POST_NOTIFICATIONS. ACCESS_NETWORK_STATE is in 1.0.0 only. Single files are chosen with `ACTION_OPEN_DOCUMENT`.

**Free-space engine** (`Ls4/f;` in 1.0.0, `Lg20;` in 1.1.0):
- **Location:** a workspace `.ashes-ws-<jobId>` under `getFilesDir()/ashes`, or under `getExternalFilesDirs()[i>0]/ashes` for secondary volumes (`La/a;->s`). The workspace contains `.nomedia` and `journal.bin`, a CRC32-protected 32-byte progress log preallocated with `posix_fallocate`.
- **Fill files:** `fill-%06d.shred`. Each is sized at available space ÷ 64, clamped to 64 MiB–1 GiB.
- **Crumb files:** `crumb-%06d.shred`, small files that fill partial blocks.
- **Name scrub** (`Ls4/f;->h`): creates many empty `names/n-<random>` files and then deletes them.
- **I/O:** `Os.open(O_CREAT|O_EXCL|O_NOFOLLOW)`, `Os.pwrite` and `Os.fsync` (`La5/c;`, `La5/d;`). Every file starts with a 64-byte header, and there is a read-back verify pass (`Ls4/f;->n`).
- **Random data:** regenerated from a 32-byte SecureRandom job key.
- **Wipe methods named in the UI:** NIST SP 800-88 Clear, DoD 5220.22-M (E) 3-pass and (ECE) 7-pass, HMG IS5 Baseline/Enhanced, BSI VSITR, RCMP TSSIT OPS-II, Schneier 7-pass, Gutmann 35-pass.
- **Cleanup:** an ownership-checked `Os.remove` (`Ll4/i;->c`). After a reboot, `BootCleanupReceiver` removes leftovers.

**File shred over SAF** (`Ly4/c;->e` in 1.0.0, `Lbe;->d` in 1.1.0): `openFileDescriptor("rw")`, then pwrite passes with an fsync per pass, then `Os.ftruncate(0)`, then two `renameDocument` calls to random names, then `deleteDocument`.

**Persistence:**
- 1.0.0 contains WorkManager (`RecoveryWorker` plus the androidx.work manifest components). It also contains Room, but only as WorkManager's own `androidx.work.workdb` schema (WorkSpec, WorkTag, …). No app-defined Room tables were found.
- 1.1.0 removes WorkManager, Room and `RecoveryWorker`, and adds `NativeIo.fadviseDontNeed` (`lib/*/libashes_io.so`).
- The only SharedPreferences are WorkManager's (1.0.0 only). There is no DataStore.

## Extirpater (us.spotco.extirpater)

- **Permissions:** none. It only uses app-private cache directories.
- **Code changes 1.6 → 1.8:** the decompiled app code is identical apart from the About text (1.6-33/GPLv3 versus 1.8-35/AGPL-3.0).
- **Targets** (`MainActivity.onCreate`): `getCacheDir()` (internal) and `getExternalCacheDirs()[1 or 0]`.
- **File-table fill** (`Drive$Eraser.doInBackground`): on by default (`MainActivity.fillFileTable` = true). It creates 20,000 (internal) or 2,000 (external) **empty** files named `Extirpater_Temp-<16 random chars>` using `createNewFile`, then deletes them (`Utils.deleteFilesByPrefix`).
- **Free-space fill:** creates `freeSpace/20,000,000` files with the same name pattern. Each one gets a single `FileOutputStream.write` of 20 MB, followed by `flush()` and `close()`. There is **no fsync**. Filling stops when less than 20 MB is free.
- **Data source** (`Drive.getDataArray`): selected by `dataOutput`, which defaults to 1 (java.util.Random). The options are XORShift, MersenneTwister, CMWC4096 and SecureRandom. The "Zeroes" option actually writes **0xFF** bytes (`generateByteArray(255, …)`). It is single pass only.
- **Cleanup:** all `/Extirpater_Temp-` files are deleted in `onPostExecute` and again in `Drive.<init>`.
- **Logging:** logcat only (`Log.d("Extirpater", …)`). There are no prefs, database or log files.

## Not determined
- What `libashes_io.so` does inside the native code. It was not disassembled; its role (posix_fadvise DONTNEED) is inferred from the method name only.
- What `shredder_auth_gate_key` in Shredder 1.6.1 refers to.
- The exact Ashes pass byte sequences for each named standard. Only the names and descriptions were extracted; the pattern tables were not decoded.
- Runtime behaviour. Everything above comes from static code and strings only.
