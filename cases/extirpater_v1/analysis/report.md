# Forensic report: extirpater_v1

- Package: `us.spotco.extirpater`
- Acquired (UTC): 2026-12-15T21:48:09.244413+00:00
- ro.product.model: SM-A5560
- ro.build.version.release: 15
- ro.build.version.sdk: 35
- ro.build.fingerprint: Samsung/a55x/a55x:15/V417IR/292:user/release-keys
- ro.build.version.security_patch: 2025-05-05
- Report generated (UTC): 2026-12-15T21:49:36.474026+00:00

## Evidence of tool execution

- versionCode: 33
- versionName: 1.6
- lastUpdateTime: 2026-12-16
- firstInstallTime: 2026-12-16
- usagestats lines mentioning the package: 12
  - `time="2026-12-16 02:46:31" type=STANDBY_BUCKET_CHANGED package=us.spotco.extirpater standbyBucket=5 reason=d flags=0x0`
  - `time="2026-12-16 02:46:33" type=ACTIVITY_RESUMED package=us.spotco.extirpater class=us.spotco.extirpater.MainActivity instanceId=193654790 taskRootPackage=us.sp`
  - `package=us.spotco.extirpater totalTimeUsed="00:00" lastTimeUsed="2026-12-16 02:46:33" totalTimeVisible="00:00" lastTimeVisible="2026-12-16 02:46:33" lastTimeCom`
  - `package=us.spotco.extirpater`
  - `package=us.spotco.extirpater totalTimeUsed="00:00" lastTimeUsed="2026-12-16 02:46:33" totalTimeVisible="00:00" lastTimeVisible="2026-12-16 02:46:33" lastTimeCom`
  - `package=us.spotco.extirpater`
  - `package=us.spotco.extirpater totalTimeUsed="00:00" lastTimeUsed="2026-12-16 02:46:33" totalTimeVisible="00:00" lastTimeVisible="2026-12-16 02:46:33" lastTimeCom`
  - `package=us.spotco.extirpater`
  - `package=us.spotco.extirpater totalTimeUsed="00:00" lastTimeUsed="2026-12-16 02:46:33" totalTimeVisible="00:00" lastTimeVisible="2026-12-16 02:46:33" lastTimeCom`
  - `package=us.spotco.extirpater`

## Integrity

- Device-side tar SHA-256: {'app.tar': 'cf5359d24ae432b441c125bc2b67a5994fcae7142f9e1ad18105d0ca7bc25500', 'sdcard.tar': 'e20a48692732435328c6bc9f52b7533fed2d4bfbe578a6c5f5c4f9f201393913', 'mediastore.tar': 'd286fd8b88d79d247d4139d5d35132ee4b2c015753612058d32a2f71e3828211'}
- 28/28 acquired files match hashes.csv

## Wipe outcome per test file

| Test file | Status | % original blocks | Overwrite pattern |
|---|---|---|---|
| DF_extirpater_v1_jpg1.jpg | removed |  |  |
| DF_extirpater_v1_jpg2.jpg | removed |  |  |
| DF_extirpater_v1_pdf1.pdf | removed |  |  |
| DF_extirpater_v1_pdf2.pdf | removed |  |  |
| DF_extirpater_v1_doc1.doc | removed |  |  |
| DF_extirpater_v1_doc2.doc | removed |  |  |
| DF_extirpater_v1_txt1.txt | removed |  |  |
| DF_extirpater_v1_txt2.txt | removed |  |  |

## Traces of wiped files

- Evidence completeness (test files with at least one trace): 8/8 = 100.0%
- log: 26 hits
- sqlite: 28 hits
- sqlite-wal: 107 hits

| Test file | Evidence file | Type | Matched | Count |
|---|---|---|---|---|
| DF_extirpater_v1_jpg1.jpg | `logcat.txt` | log | name (utf8) | 3 |
| DF_extirpater_v1_jpg2.jpg | `logcat.txt` | log | name (utf8) | 3 |
| DF_extirpater_v1_pdf1.pdf | `logcat.txt` | log | name (utf8) | 3 |
| DF_extirpater_v1_pdf2.pdf | `logcat.txt` | log | name (utf8) | 3 |
| DF_extirpater_v1_doc1.doc | `logcat.txt` | log | name (utf8) | 5 |
| DF_extirpater_v1_doc2.doc | `logcat.txt` | log | name (utf8) | 3 |
| DF_extirpater_v1_txt1.txt | `logcat.txt` | log | name (utf8) | 3 |
| DF_extirpater_v1_txt2.txt | `logcat.txt` | log | name (utf8) | 3 |
| DF_extirpater_v1_jpg1.jpg | `mediastore\data\data\com.android.providers.media.module\databases\external.db` | sqlite | name (utf8) | 4 |
| DF_extirpater_v1_jpg2.jpg | `mediastore\data\data\com.android.providers.media.module\databases\external.db` | sqlite | name (utf8) | 4 |
| DF_extirpater_v1_pdf1.pdf | `mediastore\data\data\com.android.providers.media.module\databases\external.db` | sqlite | name (utf8) | 4 |
| DF_extirpater_v1_pdf2.pdf | `mediastore\data\data\com.android.providers.media.module\databases\external.db` | sqlite | name (utf8) | 4 |
| DF_extirpater_v1_doc1.doc | `mediastore\data\data\com.android.providers.media.module\databases\external.db` | sqlite | name (utf8) | 4 |
| DF_extirpater_v1_doc2.doc | `mediastore\data\data\com.android.providers.media.module\databases\external.db` | sqlite | name (utf8) | 4 |
| DF_extirpater_v1_txt1.txt | `mediastore\data\data\com.android.providers.media.module\databases\external.db` | sqlite | name (utf8) | 4 |
| DF_extirpater_v1_jpg1.jpg | `mediastore\data\data\com.android.providers.media.module\databases\external.db-wal` | sqlite-wal | name (utf8) | 21 |
| DF_extirpater_v1_jpg2.jpg | `mediastore\data\data\com.android.providers.media.module\databases\external.db-wal` | sqlite-wal | name (utf8) | 19 |
| DF_extirpater_v1_pdf1.pdf | `mediastore\data\data\com.android.providers.media.module\databases\external.db-wal` | sqlite-wal | name (utf8) | 19 |
| DF_extirpater_v1_pdf2.pdf | `mediastore\data\data\com.android.providers.media.module\databases\external.db-wal` | sqlite-wal | name (utf8) | 16 |
| DF_extirpater_v1_doc1.doc | `mediastore\data\data\com.android.providers.media.module\databases\external.db-wal` | sqlite-wal | name (utf8) | 12 |
| DF_extirpater_v1_doc2.doc | `mediastore\data\data\com.android.providers.media.module\databases\external.db-wal` | sqlite-wal | name (utf8) | 8 |
| DF_extirpater_v1_txt1.txt | `mediastore\data\data\com.android.providers.media.module\databases\external.db-wal` | sqlite-wal | name (utf8) | 8 |
| DF_extirpater_v1_txt2.txt | `mediastore\data\data\com.android.providers.media.module\databases\external.db-wal` | sqlite-wal | name (utf8) | 4 |

## Timeline (UTC)

- 2026-12-15T21:46:34+00:00  test file written: DF_extirpater_v1_jpg1.jpg
- 2026-12-15T21:46:35+00:00  test file written: DF_extirpater_v1_doc1.doc
- 2026-12-15T21:46:35+00:00  test file written: DF_extirpater_v1_doc2.doc
- 2026-12-15T21:46:35+00:00  test file written: DF_extirpater_v1_jpg2.jpg
- 2026-12-15T21:46:35+00:00  test file written: DF_extirpater_v1_pdf1.pdf
- 2026-12-15T21:46:35+00:00  test file written: DF_extirpater_v1_pdf2.pdf
- 2026-12-15T21:46:35+00:00  test file written: DF_extirpater_v1_txt1.txt
- 2026-12-15T21:46:36+00:00  test file written: DF_extirpater_v1_txt2.txt
- 2026-12-15T21:48:09.244413+00:00  acquisition started
