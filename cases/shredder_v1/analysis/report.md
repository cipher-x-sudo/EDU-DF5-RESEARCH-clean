# Forensic report: shredder_v1

- Package: `com.viruchith.shredder`
- Acquired (UTC): 2026-12-15T21:37:28.582839+00:00
- ro.product.model: SM-A5560
- ro.build.version.release: 15
- ro.build.version.sdk: 35
- ro.build.fingerprint: Samsung/a55x/a55x:15/V417IR/292:user/release-keys
- ro.build.version.security_patch: 2025-05-05
- Report generated (UTC): 2026-12-15T21:49:35.586295+00:00

## Evidence of tool execution

- versionCode: 1
- versionName: 1.0
- lastUpdateTime: 2026-12-16
- firstInstallTime: 2026-12-16
- usagestats lines mentioning the package: 17
  - `time="2026-12-16 02:35:26" type=STANDBY_BUCKET_CHANGED package=com.viruchith.shredder standbyBucket=5 reason=d flags=0x0`
  - `time="2026-12-16 02:35:39" type=ACTIVITY_RESUMED package=com.viruchith.shredder class=com.viruchith.shredder.MainActivity instanceId=85881898 taskRootPackage=co`
  - `time="2026-12-16 02:35:47" type=ACTIVITY_PAUSED package=com.viruchith.shredder class=com.viruchith.shredder.MainActivity instanceId=85881898 taskRootPackage=com`
  - `time="2026-12-16 02:35:47" type=ACTIVITY_RESUMED package=com.viruchith.shredder class=com.viruchith.shredder.MainActivity instanceId=230191852 taskRootPackage=c`
  - `time="2026-12-16 02:35:48" type=ACTIVITY_STOPPED package=com.viruchith.shredder class=com.viruchith.shredder.MainActivity instanceId=85881898 taskRootPackage=co`
  - `time="2026-12-16 02:36:47" type=FOREGROUND_SERVICE_START package=com.viruchith.shredder class=com.viruchith.shredder.ShredderService flags=0x0`
  - `time="2026-12-16 02:36:47" type=FOREGROUND_SERVICE_STOP package=com.viruchith.shredder class=com.viruchith.shredder.ShredderService flags=0x0`
  - `package=com.viruchith.shredder totalTimeUsed="00:08" lastTimeUsed="2026-12-16 02:35:47" totalTimeVisible="00:09" lastTimeVisible="2026-12-16 02:35:48" lastTimeC`
  - `package=com.viruchith.shredder`
  - `package=com.viruchith.shredder totalTimeUsed="00:08" lastTimeUsed="2026-12-16 02:35:47" totalTimeVisible="00:09" lastTimeVisible="2026-12-16 02:35:48" lastTimeC`

## Integrity

- Device-side tar SHA-256: {'app.tar': '5ced1293cef9f1aa1a58d1e72c7143a163fddc6182b380985a596889bde97b85', 'sdcard.tar': '526ad6ffb93cf1bc0c0f1e1313d8eb377f0ef840060a2ef9e9dad0bb8af0e460', 'mediastore.tar': '3b2d41c5b2dba2f539a051aed84d77241659853fb95259257bfbd9eec9649941'}
- 30/30 acquired files match hashes.csv

## Wipe outcome per test file

| Test file | Status | % original blocks | Overwrite pattern |
|---|---|---|---|
| DF_shredder_v1_jpg1.jpg | removed |  |  |
| DF_shredder_v1_jpg2.jpg | removed |  |  |
| DF_shredder_v1_pdf1.pdf | removed |  |  |
| DF_shredder_v1_pdf2.pdf | removed |  |  |
| DF_shredder_v1_doc1.doc | removed |  |  |
| DF_shredder_v1_doc2.doc | removed |  |  |
| DF_shredder_v1_txt1.txt | removed |  |  |
| DF_shredder_v1_txt2.txt | removed |  |  |

## Traces of wiped files

- Evidence completeness (test files with at least one trace): 8/8 = 100.0%
- log: 24 hits
- sqlite: 16 hits
- sqlite-wal: 115 hits

| Test file | Evidence file | Type | Matched | Count |
|---|---|---|---|---|
| DF_shredder_v1_jpg1.jpg | `logcat.txt` | log | name (utf8) | 3 |
| DF_shredder_v1_jpg2.jpg | `logcat.txt` | log | name (utf8) | 3 |
| DF_shredder_v1_pdf1.pdf | `logcat.txt` | log | name (utf8) | 3 |
| DF_shredder_v1_pdf2.pdf | `logcat.txt` | log | name (utf8) | 3 |
| DF_shredder_v1_doc1.doc | `logcat.txt` | log | name (utf8) | 3 |
| DF_shredder_v1_doc2.doc | `logcat.txt` | log | name (utf8) | 3 |
| DF_shredder_v1_txt1.txt | `logcat.txt` | log | name (utf8) | 3 |
| DF_shredder_v1_txt2.txt | `logcat.txt` | log | name (utf8) | 3 |
| DF_shredder_v1_jpg1.jpg | `mediastore\data\data\com.android.providers.media.module\databases\external.db` | sqlite | name (utf8) | 4 |
| DF_shredder_v1_jpg2.jpg | `mediastore\data\data\com.android.providers.media.module\databases\external.db` | sqlite | name (utf8) | 4 |
| DF_shredder_v1_pdf1.pdf | `mediastore\data\data\com.android.providers.media.module\databases\external.db` | sqlite | name (utf8) | 4 |
| DF_shredder_v1_pdf2.pdf | `mediastore\data\data\com.android.providers.media.module\databases\external.db` | sqlite | name (utf8) | 4 |
| DF_shredder_v1_jpg1.jpg | `mediastore\data\data\com.android.providers.media.module\databases\external.db-wal` | sqlite-wal | name (utf8) | 21 |
| DF_shredder_v1_jpg2.jpg | `mediastore\data\data\com.android.providers.media.module\databases\external.db-wal` | sqlite-wal | name (utf8) | 21 |
| DF_shredder_v1_pdf1.pdf | `mediastore\data\data\com.android.providers.media.module\databases\external.db-wal` | sqlite-wal | name (utf8) | 21 |
| DF_shredder_v1_pdf2.pdf | `mediastore\data\data\com.android.providers.media.module\databases\external.db-wal` | sqlite-wal | name (utf8) | 18 |
| DF_shredder_v1_doc1.doc | `mediastore\data\data\com.android.providers.media.module\databases\external.db-wal` | sqlite-wal | name (utf8) | 14 |
| DF_shredder_v1_doc2.doc | `mediastore\data\data\com.android.providers.media.module\databases\external.db-wal` | sqlite-wal | name (utf8) | 10 |
| DF_shredder_v1_txt1.txt | `mediastore\data\data\com.android.providers.media.module\databases\external.db-wal` | sqlite-wal | name (utf8) | 6 |
| DF_shredder_v1_txt2.txt | `mediastore\data\data\com.android.providers.media.module\databases\external.db-wal` | sqlite-wal | name (utf8) | 4 |

## Timeline (UTC)

- 2026-12-15T21:35:33+00:00  test file written: DF_shredder_v1_doc1.doc
- 2026-12-15T21:35:33+00:00  test file written: DF_shredder_v1_doc2.doc
- 2026-12-15T21:35:33+00:00  test file written: DF_shredder_v1_jpg1.jpg
- 2026-12-15T21:35:33+00:00  test file written: DF_shredder_v1_jpg2.jpg
- 2026-12-15T21:35:33+00:00  test file written: DF_shredder_v1_pdf1.pdf
- 2026-12-15T21:35:33+00:00  test file written: DF_shredder_v1_pdf2.pdf
- 2026-12-15T21:35:33+00:00  test file written: DF_shredder_v1_txt1.txt
- 2026-12-15T21:35:34+00:00  test file written: DF_shredder_v1_txt2.txt
- 2026-12-15T21:37:28.582839+00:00  acquisition started
