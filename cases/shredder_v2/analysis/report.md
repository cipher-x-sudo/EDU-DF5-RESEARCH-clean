# Forensic report: shredder_v2

- Package: `com.viruchith.shredder`
- Acquired (UTC): 2026-12-15T21:53:55.633262+00:00
- ro.product.model: SM-A5560
- ro.build.version.release: 15
- ro.build.version.sdk: 35
- ro.build.fingerprint: Samsung/a55x/a55x:15/V417IR/292:user/release-keys
- ro.build.version.security_patch: 2025-05-05
- Report generated (UTC): 2026-12-15T21:54:03.121629+00:00

## Evidence of tool execution

- versionCode: 8
- versionName: 1.6.1
- lastUpdateTime: 2026-12-16
- firstInstallTime: 2026-12-16
- usagestats lines mentioning the package: 24
  - `time="2026-12-16 02:37:59" type=STANDBY_BUCKET_CHANGED package=com.viruchith.shredder standbyBucket=5 reason=d flags=0x0`
  - `time="2026-12-16 02:37:59" type=ACTIVITY_RESUMED package=com.viruchith.shredder class=com.viruchith.shredder.MainActivity instanceId=214794854 taskRootPackage=c`
  - `time="2026-12-16 02:38:17" type=ACTIVITY_STOPPED package=com.viruchith.shredder class=com.viruchith.shredder.MainActivity instanceId=214794854 taskRootPackage=c`
  - `time="2026-12-16 02:51:19" type=ACTIVITY_RESUMED package=com.viruchith.shredder class=com.viruchith.shredder.MainActivity instanceId=11016067 taskRootPackage=co`
  - `time="2026-12-16 02:51:52" type=ACTIVITY_STOPPED package=com.viruchith.shredder class=com.viruchith.shredder.MainActivity instanceId=11016067 taskRootPackage=co`
  - `time="2026-12-16 02:51:52" type=ACTIVITY_RESUMED package=com.viruchith.shredder class=com.viruchith.shredder.MainActivity instanceId=54836547 taskRootPackage=co`
  - `time="2026-12-16 02:52:09" type=ACTIVITY_PAUSED package=com.viruchith.shredder class=com.viruchith.shredder.MainActivity instanceId=54836547 taskRootPackage=com`
  - `time="2026-12-16 02:52:09" type=ACTIVITY_RESUMED package=com.android.permissioncontroller class=com.android.permissioncontroller.permission.ui.GrantPermissionsA`
  - `time="2026-12-16 02:52:24" type=ACTIVITY_PAUSED package=com.android.permissioncontroller class=com.android.permissioncontroller.permission.ui.GrantPermissionsAc`
  - `time="2026-12-16 02:52:24" type=ACTIVITY_RESUMED package=com.viruchith.shredder class=com.viruchith.shredder.MainActivity instanceId=54836547 taskRootPackage=co`

## Integrity

- Device-side tar SHA-256: {'app.tar': '6225be5867ea549a4763d34ca25e12597ab9f5a00b179d3be1de1b3e352af621', 'sdcard.tar': 'c5ce6971bbc2e819c700dddb4d64107193470974c9a1860e5de4ed04c536ca63', 'mediastore.tar': 'b258544c1363d6a0a3ebd53e86cac4fc8bc518dee0a4d904d126957354ff3412'}
- 39/39 acquired files match hashes.csv

## Wipe outcome per test file

| Test file | Status | % original blocks | Overwrite pattern |
|---|---|---|---|
| DF_shredder_v2_jpg1.jpg | overwritten in place | 0.0 | mixed/random |
| DF_shredder_v2_jpg2.jpg | overwritten in place | 0.0 | mixed/random |
| DF_shredder_v2_pdf1.pdf | overwritten in place | 0.0 | mixed/random |
| DF_shredder_v2_pdf2.pdf | overwritten in place | 0.0 | mixed/random |
| DF_shredder_v2_doc1.doc | overwritten in place | 0.0 | mixed/random |
| DF_shredder_v2_doc2.doc | overwritten in place | 0.0 | mixed/random |
| DF_shredder_v2_txt1.txt | overwritten in place | 0.0 | mixed/random |
| DF_shredder_v2_txt2.txt | overwritten in place | 0.0 | mixed/random |

## Traces of wiped files

- Evidence completeness (test files with at least one trace): 8/8 = 100.0%
- log: 28 hits
- sqlite: 32 hits
- sqlite-wal: 194 hits

| Test file | Evidence file | Type | Matched | Count |
|---|---|---|---|---|
| DF_shredder_v2_jpg1.jpg | `logcat.txt` | log | name (utf8) | 5 |
| DF_shredder_v2_jpg2.jpg | `logcat.txt` | log | name (utf8) | 5 |
| DF_shredder_v2_pdf1.pdf | `logcat.txt` | log | name (utf8) | 3 |
| DF_shredder_v2_pdf2.pdf | `logcat.txt` | log | name (utf8) | 3 |
| DF_shredder_v2_doc1.doc | `logcat.txt` | log | name (utf8) | 3 |
| DF_shredder_v2_doc2.doc | `logcat.txt` | log | name (utf8) | 3 |
| DF_shredder_v2_txt1.txt | `logcat.txt` | log | name (utf8) | 3 |
| DF_shredder_v2_txt2.txt | `logcat.txt` | log | name (utf8) | 3 |
| DF_shredder_v2_jpg1.jpg | `mediastore\data\data\com.android.providers.media.module\databases\external.db` | sqlite | name (utf8) | 4 |
| DF_shredder_v2_jpg2.jpg | `mediastore\data\data\com.android.providers.media.module\databases\external.db` | sqlite | name (utf8) | 4 |
| DF_shredder_v2_pdf1.pdf | `mediastore\data\data\com.android.providers.media.module\databases\external.db` | sqlite | name (utf8) | 4 |
| DF_shredder_v2_pdf2.pdf | `mediastore\data\data\com.android.providers.media.module\databases\external.db` | sqlite | name (utf8) | 4 |
| DF_shredder_v2_doc1.doc | `mediastore\data\data\com.android.providers.media.module\databases\external.db` | sqlite | name (utf8) | 4 |
| DF_shredder_v2_doc2.doc | `mediastore\data\data\com.android.providers.media.module\databases\external.db` | sqlite | name (utf8) | 4 |
| DF_shredder_v2_txt1.txt | `mediastore\data\data\com.android.providers.media.module\databases\external.db` | sqlite | name (utf8) | 4 |
| DF_shredder_v2_txt2.txt | `mediastore\data\data\com.android.providers.media.module\databases\external.db` | sqlite | name (utf8) | 4 |
| DF_shredder_v2_jpg1.jpg | `mediastore\data\data\com.android.providers.media.module\databases\external.db-wal` | sqlite-wal | name (utf8) | 24 |
| DF_shredder_v2_jpg2.jpg | `mediastore\data\data\com.android.providers.media.module\databases\external.db-wal` | sqlite-wal | name (utf8) | 24 |
| DF_shredder_v2_pdf1.pdf | `mediastore\data\data\com.android.providers.media.module\databases\external.db-wal` | sqlite-wal | name (utf8) | 24 |
| DF_shredder_v2_pdf2.pdf | `mediastore\data\data\com.android.providers.media.module\databases\external.db-wal` | sqlite-wal | name (utf8) | 24 |
| DF_shredder_v2_doc1.doc | `mediastore\data\data\com.android.providers.media.module\databases\external.db-wal` | sqlite-wal | name (utf8) | 24 |
| DF_shredder_v2_doc2.doc | `mediastore\data\data\com.android.providers.media.module\databases\external.db-wal` | sqlite-wal | name (utf8) | 24 |
| DF_shredder_v2_txt1.txt | `mediastore\data\data\com.android.providers.media.module\databases\external.db-wal` | sqlite-wal | name (utf8) | 24 |
| DF_shredder_v2_txt2.txt | `mediastore\data\data\com.android.providers.media.module\databases\external.db-wal` | sqlite-wal | name (utf8) | 26 |

## Timeline (UTC)

- 2026-12-15T21:51:41+00:00  test file written: DF_shredder_v2_jpg1.jpg
- 2026-12-15T21:51:41+00:00  test file written: DF_shredder_v2_jpg2.jpg
- 2026-12-15T21:51:42+00:00  test file written: DF_shredder_v2_doc1.doc
- 2026-12-15T21:51:42+00:00  test file written: DF_shredder_v2_doc2.doc
- 2026-12-15T21:51:42+00:00  test file written: DF_shredder_v2_pdf1.pdf
- 2026-12-15T21:51:42+00:00  test file written: DF_shredder_v2_pdf2.pdf
- 2026-12-15T21:51:42+00:00  test file written: DF_shredder_v2_txt1.txt
- 2026-12-15T21:51:42+00:00  test file written: DF_shredder_v2_txt2.txt
- 2026-12-15T21:53:55.633262+00:00  acquisition started
