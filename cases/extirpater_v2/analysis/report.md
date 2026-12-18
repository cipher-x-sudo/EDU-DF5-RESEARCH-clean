# Forensic report: extirpater_v2

- Package: `us.spotco.extirpater`
- Acquired (UTC): 2026-12-15T21:49:11.039711+00:00
- ro.product.model: SM-A5560
- ro.build.version.release: 15
- ro.build.version.sdk: 35
- ro.build.fingerprint: Samsung/a55x/a55x:15/V417IR/292:user/release-keys
- ro.build.version.security_patch: 2025-05-05
- Report generated (UTC): 2026-12-15T21:49:36.729808+00:00

## Evidence of tool execution

- versionCode: 35
- versionName: 1.8
- lastUpdateTime: 2026-12-16
- firstInstallTime: 2026-12-16
- usagestats lines mentioning the package: 14
  - `time="2026-12-16 02:46:31" type=STANDBY_BUCKET_CHANGED package=us.spotco.extirpater standbyBucket=5 reason=d flags=0x0`
  - `time="2026-12-16 02:46:33" type=ACTIVITY_RESUMED package=us.spotco.extirpater class=us.spotco.extirpater.MainActivity instanceId=193654790 taskRootPackage=us.sp`
  - `time="2026-12-16 02:48:23" type=ACTIVITY_STOPPED package=us.spotco.extirpater class=us.spotco.extirpater.MainActivity instanceId=193654790 taskRootPackage=us.sp`
  - `time="2026-12-16 02:48:25" type=ACTIVITY_RESUMED package=us.spotco.extirpater class=us.spotco.extirpater.MainActivity instanceId=237955584 taskRootPackage=us.sp`
  - `package=us.spotco.extirpater totalTimeUsed="01:50" lastTimeUsed="2026-12-16 02:48:25" totalTimeVisible="01:50" lastTimeVisible="2026-12-16 02:48:25" lastTimeCom`
  - `package=us.spotco.extirpater`
  - `package=us.spotco.extirpater totalTimeUsed="01:50" lastTimeUsed="2026-12-16 02:48:25" totalTimeVisible="01:50" lastTimeVisible="2026-12-16 02:48:25" lastTimeCom`
  - `package=us.spotco.extirpater`
  - `package=us.spotco.extirpater totalTimeUsed="01:50" lastTimeUsed="2026-12-16 02:48:25" totalTimeVisible="01:50" lastTimeVisible="2026-12-16 02:48:25" lastTimeCom`
  - `package=us.spotco.extirpater`

## Integrity

- Device-side tar SHA-256: {'app.tar': 'a7ce637cd90d19401d5d94fee4be53e79a866ee81ad79d9221f3fd605cec076e', 'sdcard.tar': '1c9f51ba811335ead7f44338054cbb3869896bfec050ce20cbc607c3ef5ecf97', 'mediastore.tar': '45f8bc2621ab87ee2ba7b2c4530471a280d64c33b1adab891581b2756fcf1f72'}
- 29/29 acquired files match hashes.csv

## Wipe outcome per test file

| Test file | Status | % original blocks | Overwrite pattern |
|---|---|---|---|
| DF_extirpater_v2_jpg1.jpg | removed |  |  |
| DF_extirpater_v2_jpg2.jpg | removed |  |  |
| DF_extirpater_v2_pdf1.pdf | removed |  |  |
| DF_extirpater_v2_pdf2.pdf | removed |  |  |
| DF_extirpater_v2_doc1.doc | removed |  |  |
| DF_extirpater_v2_doc2.doc | removed |  |  |
| DF_extirpater_v2_txt1.txt | removed |  |  |
| DF_extirpater_v2_txt2.txt | removed |  |  |

## Traces of wiped files

- Evidence completeness (test files with at least one trace): 8/8 = 100.0%
- log: 24 hits
- sqlite: 20 hits
- sqlite-wal: 123 hits

| Test file | Evidence file | Type | Matched | Count |
|---|---|---|---|---|
| DF_extirpater_v2_jpg1.jpg | `logcat.txt` | log | name (utf8) | 3 |
| DF_extirpater_v2_jpg2.jpg | `logcat.txt` | log | name (utf8) | 3 |
| DF_extirpater_v2_pdf1.pdf | `logcat.txt` | log | name (utf8) | 3 |
| DF_extirpater_v2_pdf2.pdf | `logcat.txt` | log | name (utf8) | 3 |
| DF_extirpater_v2_doc1.doc | `logcat.txt` | log | name (utf8) | 3 |
| DF_extirpater_v2_doc2.doc | `logcat.txt` | log | name (utf8) | 3 |
| DF_extirpater_v2_txt1.txt | `logcat.txt` | log | name (utf8) | 3 |
| DF_extirpater_v2_txt2.txt | `logcat.txt` | log | name (utf8) | 3 |
| DF_extirpater_v2_jpg1.jpg | `mediastore\data\data\com.android.providers.media.module\databases\external.db` | sqlite | name (utf8) | 4 |
| DF_extirpater_v2_jpg2.jpg | `mediastore\data\data\com.android.providers.media.module\databases\external.db` | sqlite | name (utf8) | 4 |
| DF_extirpater_v2_pdf1.pdf | `mediastore\data\data\com.android.providers.media.module\databases\external.db` | sqlite | name (utf8) | 4 |
| DF_extirpater_v2_pdf2.pdf | `mediastore\data\data\com.android.providers.media.module\databases\external.db` | sqlite | name (utf8) | 4 |
| DF_extirpater_v2_doc1.doc | `mediastore\data\data\com.android.providers.media.module\databases\external.db` | sqlite | name (utf8) | 4 |
| DF_extirpater_v2_jpg1.jpg | `mediastore\data\data\com.android.providers.media.module\databases\external.db-wal` | sqlite-wal | name (utf8) | 21 |
| DF_extirpater_v2_jpg2.jpg | `mediastore\data\data\com.android.providers.media.module\databases\external.db-wal` | sqlite-wal | name (utf8) | 23 |
| DF_extirpater_v2_pdf1.pdf | `mediastore\data\data\com.android.providers.media.module\databases\external.db-wal` | sqlite-wal | name (utf8) | 23 |
| DF_extirpater_v2_pdf2.pdf | `mediastore\data\data\com.android.providers.media.module\databases\external.db-wal` | sqlite-wal | name (utf8) | 20 |
| DF_extirpater_v2_doc1.doc | `mediastore\data\data\com.android.providers.media.module\databases\external.db-wal` | sqlite-wal | name (utf8) | 14 |
| DF_extirpater_v2_doc2.doc | `mediastore\data\data\com.android.providers.media.module\databases\external.db-wal` | sqlite-wal | name (utf8) | 10 |
| DF_extirpater_v2_txt1.txt | `mediastore\data\data\com.android.providers.media.module\databases\external.db-wal` | sqlite-wal | name (utf8) | 8 |
| DF_extirpater_v2_txt2.txt | `mediastore\data\data\com.android.providers.media.module\databases\external.db-wal` | sqlite-wal | name (utf8) | 4 |

## Timeline (UTC)

- 2026-12-15T21:48:27+00:00  test file written: DF_extirpater_v2_jpg1.jpg
- 2026-12-15T21:48:27+00:00  test file written: DF_extirpater_v2_jpg2.jpg
- 2026-12-15T21:48:27+00:00  test file written: DF_extirpater_v2_pdf1.pdf
- 2026-12-15T21:48:28+00:00  test file written: DF_extirpater_v2_doc1.doc
- 2026-12-15T21:48:28+00:00  test file written: DF_extirpater_v2_doc2.doc
- 2026-12-15T21:48:28+00:00  test file written: DF_extirpater_v2_pdf2.pdf
- 2026-12-15T21:48:28+00:00  test file written: DF_extirpater_v2_txt1.txt
- 2026-12-15T21:48:28+00:00  test file written: DF_extirpater_v2_txt2.txt
- 2026-12-15T21:49:11.039711+00:00  acquisition started
