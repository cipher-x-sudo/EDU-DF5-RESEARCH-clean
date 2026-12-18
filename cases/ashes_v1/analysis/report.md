# Forensic report: ashes_v1

- Package: `com.norypt.ashes`
- Acquired (UTC): 2026-12-15T21:42:44.071142+00:00
- ro.product.model: SM-A5560
- ro.build.version.release: 15
- ro.build.version.sdk: 35
- ro.build.fingerprint: Samsung/a55x/a55x:15/V417IR/292:user/release-keys
- ro.build.version.security_patch: 2025-05-05
- Report generated (UTC): 2026-12-15T21:49:35.874764+00:00

## Evidence of tool execution

- versionCode: 1
- versionName: 1.0.0
- lastUpdateTime: 2026-12-16
- firstInstallTime: 2026-12-16
- usagestats lines mentioning the package: 31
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

- Device-side tar SHA-256: {'app.tar': 'da0c8c5b5c6166116cf9df7b7e1dbda94cb479c9af6392f0dbf4db1093a357a8', 'sdcard.tar': '53b8015c94a2e0a2b7cf570170cefa585ebd0d8396a89a36b08f3217d7b9c733', 'mediastore.tar': '5ad2c724c0fd2f943ec0a2237f7805baf987054090c05295ccd01f22b0be08ec'}
- 42/42 acquired files match hashes.csv

## Wipe outcome per test file

| Test file | Status | % original blocks | Overwrite pattern |
|---|---|---|---|
| DF_ashes_v1_jpg1.jpg | removed |  |  |
| DF_ashes_v1_jpg2.jpg | removed |  |  |
| DF_ashes_v1_pdf1.pdf | removed |  |  |
| DF_ashes_v1_pdf2.pdf | removed |  |  |
| DF_ashes_v1_doc1.doc | removed |  |  |
| DF_ashes_v1_doc2.doc | removed |  |  |
| DF_ashes_v1_txt1.txt | removed |  |  |
| DF_ashes_v1_txt2.txt | removed |  |  |

**Wipe residue:** 8 file(s) not created by the examiner remain in the test folder (renamed leftovers of wiped files):

| File | Size | Modified (UTC) | Content |
|---|---|---|---|
| `1od2z9b1umwjb60vqy5vsiwowqg5gau1` | 0 | 2026-12-15T21:42:16+00:00 | empty |
| `3g5g8sbd62yveho3u6zp5ewxrvoh970r` | 0 | 2026-12-15T21:42:16+00:00 | empty |
| `3z6x3yed89i7qhek8e89sf2ar66s5yop` | 0 | 2026-12-15T21:42:16+00:00 | empty |
| `4yju3wgz3prh2ru03vms57ido02f8dd8` | 0 | 2026-12-15T21:42:16+00:00 | empty |
| `cm1tl90t1m0tzqwri6lha144kvfkji0j` | 0 | 2026-12-15T21:42:16+00:00 | empty |
| `g6yxnhpbkn7f2jd88lv005wpg2ztecz7` | 0 | 2026-12-15T21:42:16+00:00 | empty |
| `lt16oirqmugumh0mngujanbjk5ec2o3s` | 0 | 2026-12-15T21:42:16+00:00 | empty |
| `ng5dze6sus8o2a93rp9k49wcj5vufroh` | 0 | 2026-12-15T21:42:16+00:00 | empty |

## Traces of wiped files

- Evidence completeness (test files with at least one trace): 8/8 = 100.0%
- log: 54 hits
- sqlite-wal: 35 hits

| Test file | Evidence file | Type | Matched | Count |
|---|---|---|---|---|
| DF_ashes_v1_jpg1.jpg | `logcat.txt` | log | name (utf8) | 9 |
| DF_ashes_v1_jpg2.jpg | `logcat.txt` | log | name (utf8) | 9 |
| DF_ashes_v1_pdf1.pdf | `logcat.txt` | log | name (utf8) | 6 |
| DF_ashes_v1_pdf2.pdf | `logcat.txt` | log | name (utf8) | 6 |
| DF_ashes_v1_doc1.doc | `logcat.txt` | log | name (utf8) | 6 |
| DF_ashes_v1_doc2.doc | `logcat.txt` | log | name (utf8) | 6 |
| DF_ashes_v1_txt1.txt | `logcat.txt` | log | name (utf8) | 6 |
| DF_ashes_v1_txt2.txt | `logcat.txt` | log | name (utf8) | 6 |
| DF_ashes_v1_pdf2.pdf | `mediastore\data\data\com.android.providers.media.module\databases\external.db-wal` | sqlite-wal | name (utf8) | 3 |
| DF_ashes_v1_doc1.doc | `mediastore\data\data\com.android.providers.media.module\databases\external.db-wal` | sqlite-wal | name (utf8) | 2 |
| DF_ashes_v1_doc2.doc | `mediastore\data\data\com.android.providers.media.module\databases\external.db-wal` | sqlite-wal | name (utf8) | 2 |
| DF_ashes_v1_txt1.txt | `mediastore\data\data\com.android.providers.media.module\databases\external.db-wal` | sqlite-wal | name (utf8) | 10 |
| DF_ashes_v1_txt2.txt | `mediastore\data\data\com.android.providers.media.module\databases\external.db-wal` | sqlite-wal | name (utf8) | 18 |

## Timeline (UTC)

- 2026-12-15T21:38:26+00:00  test file written: DF_ashes_v1_doc1.doc
- 2026-12-15T21:38:26+00:00  test file written: DF_ashes_v1_doc2.doc
- 2026-12-15T21:38:26+00:00  test file written: DF_ashes_v1_jpg1.jpg
- 2026-12-15T21:38:26+00:00  test file written: DF_ashes_v1_jpg2.jpg
- 2026-12-15T21:38:26+00:00  test file written: DF_ashes_v1_pdf1.pdf
- 2026-12-15T21:38:26+00:00  test file written: DF_ashes_v1_pdf2.pdf
- 2026-12-15T21:38:26+00:00  test file written: DF_ashes_v1_txt1.txt
- 2026-12-15T21:38:27+00:00  test file written: DF_ashes_v1_txt2.txt
- 2026-12-15T21:42:44.071142+00:00  acquisition started
