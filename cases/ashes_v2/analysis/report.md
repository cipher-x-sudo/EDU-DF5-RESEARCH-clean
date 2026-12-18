# Forensic report: ashes_v2

- Package: `com.norypt.ashes`
- Acquired (UTC): 2026-12-15T21:46:03.258815+00:00
- ro.product.model: SM-A5560
- ro.build.version.release: 15
- ro.build.version.sdk: 35
- ro.build.fingerprint: Samsung/a55x/a55x:15/V417IR/292:user/release-keys
- ro.build.version.security_patch: 2025-05-05
- Report generated (UTC): 2026-12-15T21:49:36.166554+00:00

## Evidence of tool execution

- versionCode: 2
- versionName: 1.1.0
- lastUpdateTime: 2026-12-16
- firstInstallTime: 2026-12-16
- usagestats lines mentioning the package: 44
  - `time="2026-12-16 02:38:17" type=STANDBY_BUCKET_CHANGED package=com.norypt.ashes standbyBucket=5 reason=d flags=0x0`
  - `time="2026-12-16 02:38:24" type=ACTIVITY_RESUMED package=com.norypt.ashes class=com.norypt.ashes.ui.MainActivity instanceId=26791327 taskRootPackage=com.norypt.`
  - `time="2026-12-16 02:38:36" type=ACTIVITY_PAUSED package=com.norypt.ashes class=com.norypt.ashes.ui.MainActivity instanceId=26791327 taskRootPackage=com.norypt.a`
  - `time="2026-12-16 02:38:36" type=ACTIVITY_RESUMED package=com.android.documentsui class=com.android.documentsui.picker.PickActivity instanceId=52800950 taskRootP`
  - `time="2026-12-16 02:38:36" type=ACTIVITY_STOPPED package=com.norypt.ashes class=com.norypt.ashes.ui.MainActivity instanceId=26791327 taskRootPackage=com.norypt.`
  - `time="2026-12-16 02:39:07" type=ACTIVITY_PAUSED package=com.android.documentsui class=com.android.documentsui.picker.PickActivity instanceId=52800950 taskRootPa`
  - `time="2026-12-16 02:39:07" type=ACTIVITY_RESUMED package=com.norypt.ashes class=com.norypt.ashes.ui.MainActivity instanceId=26791327 taskRootPackage=com.norypt.`
  - `time="2026-12-16 02:39:07" type=ACTIVITY_STOPPED package=com.android.documentsui class=com.android.documentsui.picker.PickActivity instanceId=52800950 taskRootP`
  - `time="2026-12-16 02:39:22" type=ACTIVITY_PAUSED package=com.norypt.ashes class=com.norypt.ashes.ui.MainActivity instanceId=26791327 taskRootPackage=com.norypt.a`
  - `time="2026-12-16 02:39:22" type=ACTIVITY_RESUMED package=com.android.documentsui class=com.android.documentsui.picker.PickActivity instanceId=135140644 taskRoot`

## Integrity

- Device-side tar SHA-256: {'app.tar': 'a4c571a599def58e0c734fe1b78b3f2b5d62dbde3fef870fb97c94fa94a8d67b', 'sdcard.tar': '20205dbbe5b3a160bdb306c736d7fc8efb32ef9872ba7f1281d5a9d58f26b90d', 'mediastore.tar': '6851b0e36cf7f3fa3f0f53080ed6bfa58bac87c968875c42fed1d92ad0ea1643'}
- 34/34 acquired files match hashes.csv

## Wipe outcome per test file

| Test file | Status | % original blocks | Overwrite pattern |
|---|---|---|---|
| DF_ashes_v2_jpg1.jpg | removed |  |  |
| DF_ashes_v2_jpg2.jpg | removed |  |  |
| DF_ashes_v2_pdf1.pdf | removed |  |  |
| DF_ashes_v2_pdf2.pdf | removed |  |  |
| DF_ashes_v2_doc1.doc | removed |  |  |
| DF_ashes_v2_doc2.doc | removed |  |  |
| DF_ashes_v2_txt1.txt | removed |  |  |
| DF_ashes_v2_txt2.txt | removed |  |  |

## Traces of wiped files

- Evidence completeness (test files with at least one trace): 8/8 = 100.0%
- log: 48 hits
- sqlite: 20 hits
- sqlite-wal: 52 hits

| Test file | Evidence file | Type | Matched | Count |
|---|---|---|---|---|
| DF_ashes_v2_jpg1.jpg | `logcat.txt` | log | name (utf8) | 9 |
| DF_ashes_v2_jpg2.jpg | `logcat.txt` | log | name (utf8) | 9 |
| DF_ashes_v2_pdf1.pdf | `logcat.txt` | log | name (utf8) | 5 |
| DF_ashes_v2_pdf2.pdf | `logcat.txt` | log | name (utf8) | 5 |
| DF_ashes_v2_doc1.doc | `logcat.txt` | log | name (utf8) | 5 |
| DF_ashes_v2_doc2.doc | `logcat.txt` | log | name (utf8) | 5 |
| DF_ashes_v2_txt1.txt | `logcat.txt` | log | name (utf8) | 5 |
| DF_ashes_v2_txt2.txt | `logcat.txt` | log | name (utf8) | 5 |
| DF_ashes_v2_jpg2.jpg | `mediastore\data\data\com.android.providers.media.module\databases\external.db` | sqlite | name (utf8) | 4 |
| DF_ashes_v2_pdf1.pdf | `mediastore\data\data\com.android.providers.media.module\databases\external.db` | sqlite | name (utf8) | 4 |
| DF_ashes_v2_pdf2.pdf | `mediastore\data\data\com.android.providers.media.module\databases\external.db` | sqlite | name (utf8) | 4 |
| DF_ashes_v2_txt1.txt | `mediastore\data\data\com.android.providers.media.module\databases\external.db` | sqlite | name (utf8) | 4 |
| DF_ashes_v2_txt2.txt | `mediastore\data\data\com.android.providers.media.module\databases\external.db` | sqlite | name (utf8) | 4 |
| DF_ashes_v2_jpg1.jpg | `mediastore\data\data\com.android.providers.media.module\databases\external.db-wal` | sqlite-wal | name (utf8) | 1 |
| DF_ashes_v2_jpg2.jpg | `mediastore\data\data\com.android.providers.media.module\databases\external.db-wal` | sqlite-wal | name (utf8) | 1 |
| DF_ashes_v2_pdf1.pdf | `mediastore\data\data\com.android.providers.media.module\databases\external.db-wal` | sqlite-wal | name (utf8) | 5 |
| DF_ashes_v2_pdf2.pdf | `mediastore\data\data\com.android.providers.media.module\databases\external.db-wal` | sqlite-wal | name (utf8) | 11 |
| DF_ashes_v2_doc1.doc | `mediastore\data\data\com.android.providers.media.module\databases\external.db-wal` | sqlite-wal | name (utf8) | 3 |
| DF_ashes_v2_doc2.doc | `mediastore\data\data\com.android.providers.media.module\databases\external.db-wal` | sqlite-wal | name (utf8) | 3 |
| DF_ashes_v2_txt1.txt | `mediastore\data\data\com.android.providers.media.module\databases\external.db-wal` | sqlite-wal | name (utf8) | 12 |
| DF_ashes_v2_txt2.txt | `mediastore\data\data\com.android.providers.media.module\databases\external.db-wal` | sqlite-wal | name (utf8) | 16 |

## Fixed vs schema-aware queries

| Metric | Fixed queries | Schema-aware | Difference |
|---|---|---|---|
| Query success rate (%) | 100.0 | 100.0 | +0.0 |
| Artifacts recovered (rows) | 1 | 1 | +0 |
| Artifact fields (non-null values) | 2 | 2 | +0 |
| Execution time (s) | 0.045 | 0.0873 | +0.0423 |

| Query | Fixed | Schema-aware | Adaptation |
|---|---|---|---|
| androidx.work.WorkName | OK (0) | OK (0) | - |
| androidx.work.WorkSpec | OK (0) | OK (0) | - |
| androidx.work.room_master_table | OK (1) | OK (1) | - |

## Timeline (UTC)

- 2026-12-15T21:43:29+00:00  test file written: DF_ashes_v2_doc1.doc
- 2026-12-15T21:43:29+00:00  test file written: DF_ashes_v2_doc2.doc
- 2026-12-15T21:43:29+00:00  test file written: DF_ashes_v2_jpg1.jpg
- 2026-12-15T21:43:29+00:00  test file written: DF_ashes_v2_jpg2.jpg
- 2026-12-15T21:43:29+00:00  test file written: DF_ashes_v2_pdf1.pdf
- 2026-12-15T21:43:29+00:00  test file written: DF_ashes_v2_pdf2.pdf
- 2026-12-15T21:43:29+00:00  test file written: DF_ashes_v2_txt1.txt
- 2026-12-15T21:43:30+00:00  test file written: DF_ashes_v2_txt2.txt
- 2026-12-15T21:46:03.258815+00:00  acquisition started
