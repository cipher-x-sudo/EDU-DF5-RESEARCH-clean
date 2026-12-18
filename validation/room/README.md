# Room schema-drift ground truth

Independent, hand-labelled ground truth of real SQLite schema drift in three open-source Android apps, built only from their committed Room schema JSONs and Migration code. No output of `E:\DF\dfx.py` was read or used.

## Apps and versions

| app | repo | DB file (on device) | versions | pairs |
|---|---|---|---|---|
| newpipe | TeamNewPipe/NewPipe | `newpipe.db` | 6, 7, 8, 9 | 6-7, 7-8, 8-9 |
| tusky | tuskyapp/Tusky | `tuskyDB` (saved here as `tuskyDB.db`) | 24-27 and 48-51 | 24-25, 25-26, 26-27, 48-49, 49-50, 50-51 |
| homeassistant | home-assistant/android (Companion) | `HomeAssistantDB` (saved here as `HomeAssistantDB.db`) | 36-41 | 36-37, 37-38, 38-39, 39-40, 40-41 |

Sources, URLs and commit SHAs: `SOURCES.md`. Evidence line numbers refer to the files at those SHAs.

Why these: all three register explicit migrations and none calls `fallbackToDestructiveMigration` (checked with `git grep`), so user data survives upgrades.
- **Home Assistant 36-37** is the main rename case: `@RenameTable` x3 and `@RenameColumn` x15 in an AutoMigrationSpec (`Migration36to37`). **40-41** is a create-new/copy/drop rebuild that maps `icon_id` (INTEGER) to `icon_name` (TEXT): a rename plus a type change. 37-38 adds a table, adds columns and changes the `sensors` primary key through a table rebuild.
- **NewPipe 6-9** has table rebuilds (create/copy/drop/rename-back) that remove a column, add columns and drop indices. 7-8 is data-only, so it is a **negative control** with zero schema changes.
- **Tusky 24-27** adds a table (`DraftEntity`), then drops one (`TootEntity`), then adds a column. **48-51** uses AutoMigration including `@DeleteColumn`.

No declared-affinity type change exists in any consecutive pair of these three apps except HA 40-41. I scanned every pair: the others change only NOT NULL or default values.

## How the DBs were built (`_scripts/build_dbs.py`)

For each `schemas/<N>.json`: run every entity's `createSql` with `${TABLE_NAME}` replaced, plus its index `createSql`, then the schema's `setupQueries` (creates `room_master_table` with the identity hash, as Room does). Then set `PRAGMA user_version=<N>`. `PRAGMA foreign_keys=OFF`. Exactly one **synthetic** row per entity table: INTEGER=1, REAL=1.5, BLOB=`b'SYNTHETIC'`, TEXT=`'SYNTHETIC_<table>_<column>'`. All columns are filled, so NOT NULL holds. A built-in assert checks each table has exactly one row. These schemas have no views or FTS tables, so nothing was skipped. Output: `<app>/v<N>/databases/<dbname>`.

## How the truths were built (`_scripts/write_truth.py`)

Every label is written by hand in the script, and each cites a Migration/AutoMigration line or a schema field. Renames come only from `@RenameTable`/`@RenameColumn` or from copy statements that map an old column to a new one. A rename is never also listed as add+remove. Column entries use the **old** table name in `table` and add `new_table` when the table was renamed. Columns of an added table are not listed separately. Index-only changes go in `index_changes`. Primary-key changes go in `constraint_changes` (extra key, not in `changes`). A consistency assert checks that the labels explain exactly the raw name differences between the two JSONs and that the types match the JSON affinities. Internal tables are ignored.

NOT NULL/default-only changes are not labelled as `type_changed`. None occur in the chosen pairs anyway.

## Labelled changes per pair

| pair | table_added | table_removed | table_renamed | column_added | column_removed | column_renamed | type_changed | index_changes | other |
|---|---|---|---|---|---|---|---|---|---|
| newpipe 6-7 | | | | 1 | 1 | | | | |
| newpipe 7-8 | | | | | | | | | (none: control) |
| newpipe 8-9 | | | | 2 | | | | 2 removed | |
| tusky 24-25 | 1 | | | | | | | | |
| tusky 25-26 | | 1 | | | | | | | |
| tusky 26-27 | | | | 1 | | | | | |
| tusky 48-49 | | | | 1 | | | | | |
| tusky 49-50 | | | | | 1 | | | | |
| tusky 50-51 | | | | 1 | | | | | |
| homeassistant 36-37 | | | 3 | | | 15 | | | |
| homeassistant 37-38 | 1 | | | 8 | | | | | 1 PK change |
| homeassistant 38-39 | | | | 4 | | | | | |
| homeassistant 39-40 | | | | 1 | | | | | |
| homeassistant 40-41 | | | | | | 2 | 2 | | |
| **total (46)** | 2 | 1 | 3 | 19 | 2 | 17 | 2 | 2 | 1 |

## Fixed forensic queries

`<app>/fixed_queries_<N>.json` exists for each old version N. Each was written from version N's schema only and covers user content, history, accounts, tokens, timestamps and URLs. A script assert checks that every listed column exists in version N.

## Caveats / not done

- NewPipe 6-7: `thumbnail_url` (TEXT) is dropped and `thumbnail_stream_id` (INTEGER) is added. They are labelled as remove + add, not as a rename. The new value is computed by a join (an UPDATE), not copied from the old column.
- HA 40-41: the old icon integer is converted to an `mdi:` name string during the copy. This is labelled as `column_renamed` (old_type INTEGER, new_type TEXT) **and** a `type_changed` entry for the same column. Deduplicate these if your scorer counts by column.
- HA 37-38: `sensors` is rebuilt with the same table name. Its new `server_id` column is labelled `column_added`, and the PK change is in `constraint_changes`.
- On a device, the DB files for Tusky and HA have no `.db` extension. The extension was added here because the task required it.
- These DBs come from the schema JSONs, not from running the real migrations. They have the same structure as a migrated DB, but SQL text formatting in `sqlite_master` may differ.
- The partial repo clones used as source data are in `E:\DF\validation\_src` (only `git show` was used to read them; nothing was executed from them).

## Spot-check of the labels (R3, 2026-12-18)

Who wrote what: the ground-truth change lists (`truth_*.json`) and the fixed queries (`fixed_queries_*.json`) were written by a
**separate AI agent** (a Claude Code sub-agent) from the apps' migration code and schema JSONs, before `dfx.py`'s evaluation ran.
They were not written by the team.

Check (`python work/spotcheck_truth.py` -> `validation/results/spotcheck.csv`), run by the main Claude Code session that runs
this project (a different agent from the one that wrote the labels), not by a team member:

- **Schema check, all 46 labels:** each label's change is visible in the two Room schema JSONs (table/column present or absent,
  affinity for type changes). Result: **46/46 consistent.**
- **Evidence check, all 46 labels:** each cited `file:line` exists at the pinned commit (read with `git show` from the blobless
  clones in `validation/_src`) and the cited lines name the table/column. Result: **46/46 ok**; for 7 labels (HA 38-39 x4,
  HA 39-40, Tusky 48-49, Tusky 50-51) the cited line is only an `AutoMigration(from, to)` declaration, so the change itself is
  evidenced by the schema JSONs alone.
- **Read by eye (15 labels):** the cited lines for HA 36-37 `@RenameTable` x3, HA 37-38 `ALTER TABLE ... ADD COLUMN server_id`
  for button_widgets, camera_widgets, media_player_controls_widgets, static_widget, template_widgets (5), and the
  `AutoMigration` lines for HA 38-39 (4 labels), HA 39-40, Tusky 48-49 and Tusky 50-51 were printed and read; all matched.
- Not checked: whether the list is *complete* beyond the schema differences (the label script's own assert covers that), and
  the fixed queries' SQL beyond the evaluation run. **A team member should repeat the eye check before the viva.**
