"""Emit hand-labelled truth_<N>_<N+1>.json and fixed_queries_<N>.json.
The labels below are written by hand from the apps' Migration code; the asserts only check that
every label is consistent with the schema JSONs and that no raw name difference is left unlabelled.
Usage: python -I write_truth.py <room_dir>"""
import json, sys
from pathlib import Path

ROOM = Path(sys.argv[1])
NP = "app/src/main/java/org/schabi/newpipe/database/Migrations.kt"
TU = "app/src/main/java/com/keylesspalace/tusky/db/AppDatabase.java"
HAM = "common/src/main/kotlin/io/homeassistant/companion/android/database/migration/DatabaseMigration.kt"
HAD = "common/src/main/kotlin/io/homeassistant/companion/android/database/AppDatabase.kt"


def ca(t, c, ty, ev): return {"kind": "column_added", "table": t, "column": c, "new_type": ty, "evidence": ev}
def cr(t, c, ty, ev): return {"kind": "column_removed", "table": t, "column": c, "old_type": ty, "evidence": ev}
def cn(t, c, nc, ty, ev, nt=None, nty=None):
    d = {"kind": "column_renamed", "table": t, "column": c, "new_column": nc, "old_type": ty, "new_type": nty or ty, "evidence": ev}
    if nt: d["new_table"] = nt
    return d


HA_RC = f"{HAM} Migration36to37 @RenameColumn"
HA_37 = f"{HAM} Migration37to38"
TRUTH = {
    ("newpipe", "newpipe.db"): {
        6: dict(changes=[
            ca("playlists", "thumbnail_stream_id", "INTEGER", f"{NP}:243 MIGRATION_6_7 ALTER TABLE `playlists` ADD COLUMN `thumbnail_stream_id` INTEGER NOT NULL DEFAULT -1"),
            cr("playlists", "thumbnail_url", "TEXT", f"{NP}:262-276 MIGRATION_6_7 playlists_new created without thumbnail_url; INSERT INTO playlists_new SELECT uid, name, is_thumbnail_permanent, thumbnail_stream_id; DROP TABLE playlists; ALTER TABLE playlists_new RENAME TO playlists. Not a rename: thumbnail_stream_id is a new INTEGER computed by UPDATE (lines 247-258), thumbnail_url is discarded"),
        ], notes="Table rebuild (create-new/copy/drop/rename-back) of playlists; table name unchanged so no table rename."),
        7: dict(changes=[], notes=f"{NP}:283 MIGRATION_7_8 is data-only (DELETE duplicate search_history rows; UPDATE search_history SET search = trim(search)). No schema change - negative control."),
        8: dict(changes=[
            ca("playlists", "display_index", "INTEGER", f"{NP}:295-313 MIGRATION_8_9 playlists_tmp with `display_index` INTEGER NOT NULL, copied with -1, DROP playlists, RENAME playlists_tmp TO playlists"),
            ca("remote_playlists", "display_index", "INTEGER", f"{NP}:318-336 MIGRATION_8_9 remote_playlists_tmp with `display_index` INTEGER NOT NULL, copied with -1, DROP/RENAME back"),
        ], index_changes=[
            {"kind": "index_removed", "table": "playlists", "index": "index_playlists_name", "evidence": f"{NP}:310-311 comment 'this also removes the index on the name'; absent from 9.json"},
            {"kind": "index_removed", "table": "remote_playlists", "index": "index_remote_playlists_name", "evidence": f"{NP}:333-334 comment; only index_remote_playlists_service_id_url recreated (line 338-341)"},
        ]),
    },
    ("tusky", "tuskyDB.db"): {
        24: dict(changes=[{"kind": "table_added", "table": "DraftEntity", "evidence": f"{TU}:405 MIGRATION_24_25 CREATE TABLE IF NOT EXISTS `DraftEntity`"}]),
        25: dict(changes=[{"kind": "table_removed", "table": "TootEntity", "evidence": f"{TU}:431 Migration25_26 DROP TABLE  `TootEntity` (old drafts; data not copied into DraftEntity)"}]),
        26: dict(changes=[ca("ConversationEntity", "s_muted", "INTEGER", f"{TU}:450 MIGRATION_26_27 ALTER TABLE `ConversationEntity` ADD COLUMN `s_muted` INTEGER NOT NULL DEFAULT 0")]),
        48: dict(changes=[ca("AccountEntity", "lastVisibleHomeTimelineStatusId", "TEXT", f"{TU}:70 @AutoMigration(from = 48, to = 49) (no spec); field present only in 49.json")]),
        49: dict(changes=[cr("AccountEntity", "activeNotifications", "TEXT", f"{TU}:71,708-709 @AutoMigration(from = 49, to = 50, spec = MIGRATION_49_50) @DeleteColumn(tableName = \"AccountEntity\", columnName = \"activeNotifications\")")]),
        50: dict(changes=[ca("AccountEntity", "notificationMarkerId", "TEXT", f"{TU}:72 @AutoMigration(from = 50, to = 51) (no spec); field present only in 51.json")]),
    },
    ("homeassistant", "HomeAssistantDB.db"): {
        36: dict(changes=[
            {"kind": "table_renamed", "table": "Authentication_List", "new_table": "authentication_list", "evidence": f"{HAM}:519-522 @RenameTable(fromTableName = \"Authentication_List\", toTableName = \"authentication_list\"); {HAD}:100 AutoMigration(36,37,spec=Migration36to37)"},
            {"kind": "table_renamed", "table": "entityStateComplications", "new_table": "entity_state_complications", "evidence": f"{HAM}:523-526 @RenameTable"},
            {"kind": "table_renamed", "table": "mediaplayctrls_widgets", "new_table": "media_player_controls_widgets", "evidence": f"{HAM}:527-530 @RenameTable"},
            cn("Authentication_List", "Username", "username", "TEXT", f"{HA_RC} :442-446", "authentication_list"),
            cn("Authentication_List", "Password", "password", "TEXT", f"{HA_RC} :447-451", "authentication_list"),
            cn("qs_tiles", "tileId", "tile_id", "TEXT", f"{HA_RC} :452-456"),
            cn("qs_tiles", "entityId", "entity_id", "TEXT", f"{HA_RC} :457-461"),
            cn("qs_tiles", "shouldVibrate", "should_vibrate", "INTEGER", f"{HA_RC} :462-466"),
            cn("qs_tiles", "authRequired", "auth_required", "INTEGER", f"{HA_RC} :467-471"),
            cn("settings", "websocketSetting", "websocket_setting", "TEXT", f"{HA_RC} :472-476"),
            cn("settings", "sensorUpdateFrequency", "sensor_update_frequency", "TEXT", f"{HA_RC} :477-481"),
            cn("camera_widgets", "entityId", "entity_id", "TEXT", f"{HA_RC} :482-486"),
            cn("entityStateComplications", "entityId", "entity_id", "TEXT", f"{HA_RC} :487-491", "entity_state_complications"),
            cn("mediaplayctrls_widgets", "entityId", "entity_id", "TEXT", f"{HA_RC} :492-496", "media_player_controls_widgets"),
            cn("mediaplayctrls_widgets", "showSkip", "show_skip", "INTEGER", f"{HA_RC} :497-501", "media_player_controls_widgets"),
            cn("mediaplayctrls_widgets", "showSeek", "show_seek", "INTEGER", f"{HA_RC} :502-506", "media_player_controls_widgets"),
            cn("mediaplayctrls_widgets", "showVolume", "show_volume", "INTEGER", f"{HA_RC} :507-511", "media_player_controls_widgets"),
            cn("mediaplayctrls_widgets", "showSource", "show_source", "INTEGER", f"{HA_RC} :512-516", "media_player_controls_widgets"),
        ]),
        37: dict(changes=[
            ca("button_widgets", "server_id", "INTEGER", f"{HA_37} {HAM}:539 ALTER TABLE `button_widgets` ADD COLUMN `server_id`"),
            ca("camera_widgets", "server_id", "INTEGER", f"{HA_37} {HAM}:540"),
            ca("media_player_controls_widgets", "server_id", "INTEGER", f"{HA_37} {HAM}:542"),
            ca("static_widget", "server_id", "INTEGER", f"{HA_37} {HAM}:544"),
            ca("template_widgets", "server_id", "INTEGER", f"{HA_37} {HAM}:545"),
            ca("notification_history", "server_id", "INTEGER", f"{HA_37} {HAM}:546 (nullable, DEFAULT NULL)"),
            ca("qs_tiles", "server_id", "INTEGER", f"{HA_37} {HAM}:547"),
            {"kind": "table_added", "table": "servers", "evidence": f"{HA_37} {HAM}:549 CREATE TABLE IF NOT EXISTS `servers`"},
            ca("sensors", "server_id", "INTEGER", f"{HA_37} {HAM}:550-558 _new_sensors with `server_id` INTEGER NOT NULL DEFAULT 0, INSERT ... SELECT (server_id not copied), DROP sensors, RENAME _new_sensors TO sensors"),
        ], constraint_changes=[
            {"kind": "primary_key_changed", "table": "sensors", "old": ["id"], "new": ["id", "server_id"], "evidence": f"{HAM}:550-552 PRIMARY KEY(`id`, `server_id`)"},
        ]),
        38: dict(changes=[
            ca("servers", c, t, f"{HAD}:101 AutoMigration(from = 38, to = 39) (no spec); field present only in 39.json")
            for c, t in [("user_id", "TEXT"), ("user_name", "TEXT"), ("user_is_owner", "INTEGER"), ("user_is_admin", "INTEGER")]
        ]),
        39: dict(changes=[ca("entity_state_complications", "show_title", "INTEGER", f"{HAD}:102 AutoMigration(from = 39, to = 40) (no spec); field present only in 40.json")]),
        40: dict(changes=[
            cn("button_widgets", "icon_id", "icon_name", "INTEGER", f"{HAM}:723-757 Migration40to41 (line 734): SELECT * FROM button_widgets, map \"icon_name\" to row.getIconName(\"icon_id\") (line 745), DROP/CREATE button_widgets with `icon_name` TEXT NOT NULL (755), re-insert", nty="TEXT"),
            {"kind": "type_changed", "table": "button_widgets", "column": "icon_id", "new_column": "icon_name", "old_type": "INTEGER", "new_type": "TEXT", "evidence": f"{HAM}:745,755 icon integer id converted to 'mdi:<name>' string; same column as the rename above"},
            cn("qs_tiles", "icon_id", "icon_name", "INTEGER", f"{HAM}:761-793 Migration40to41: put(\"icon_name\", row.getIconName(\"icon_id\")) (line 778), DROP/CREATE qs_tiles with `icon_name` TEXT (789)", nty="TEXT"),
            {"kind": "type_changed", "table": "qs_tiles", "column": "icon_id", "new_column": "icon_name", "old_type": "INTEGER", "new_type": "TEXT", "evidence": f"{HAM}:778,789 icon integer id converted to 'mdi:<name>' string; same column as the rename above"},
        ], notes="Rename+type change of the same column is listed as one column_renamed (old_type INTEGER, new_type TEXT) plus one type_changed entry; count it once if your scorer is rename-centric."),
    },
}

# Fixed forensic queries, written per OLD version from that version's schema only.
NP_BASE = {
    "search_history": ["creation_date", "service_id", "search"],
    "streams": ["uid", "service_id", "url", "title", "uploader", "uploader_url", "thumbnail_url", "upload_date"],
    "stream_history": ["stream_id", "access_date", "repeat_count"],
    "stream_state": ["stream_id", "progress_time"],
    "subscriptions": ["uid", "url", "name", "avatar_url"],
    "playlist_stream_join": ["playlist_id", "stream_id", "join_index"],
    "remote_playlists": ["uid", "name", "url", "uploader", "thumbnail_url"],
}
TU_24 = {
    "AccountEntity": ["id", "domain", "accessToken", "accountId", "username", "displayName", "profilePictureUrl", "lastNotificationId"],
    "TootEntity": ["uid", "text", "urls", "contentWarning", "inReplyToId", "inReplyToUsername", "visibility"],
    "TimelineStatusEntity": ["serverId", "url", "timelineUserId", "authorServerId", "content", "createdAt", "attachments", "mentions"],
    "TimelineAccountEntity": ["serverId", "username", "displayName", "url", "avatar"],
    "ConversationEntity": ["accountId", "id", "accounts", "s_url", "s_account", "s_content", "s_createdAt"],
}
DRAFT = ["id", "accountId", "inReplyToId", "content", "contentWarning", "attachments", "failedToSend"]
TU_48 = {
    "AccountEntity": ["id", "domain", "accessToken", "clientId", "clientSecret", "accountId", "username", "displayName", "profilePictureUrl", "lastNotificationId"],
    "DraftEntity": DRAFT + ["scheduledAt", "statusId"],
    "TimelineStatusEntity": ["serverId", "url", "timelineUserId", "authorServerId", "content", "createdAt", "editedAt", "attachments", "mentions"],
    "TimelineAccountEntity": ["serverId", "username", "displayName", "url", "avatar"],
    "ConversationEntity": ["accountId", "id", "accounts", "s_url", "s_account", "s_content", "s_createdAt"],
}
TU_49 = {**TU_48, "AccountEntity": TU_48["AccountEntity"] + ["lastVisibleHomeTimelineStatusId"]}
HA_36 = {
    "Authentication_List": ["host", "Username", "Password"],
    "notification_history": ["id", "received", "message", "data", "source"],
    "sensors": ["id", "name", "type", "state", "last_sent_state"],
    "button_widgets": ["id", "domain", "service", "service_data", "label"],
    "camera_widgets": ["id", "entityId"],
    "mediaplayctrls_widgets": ["id", "entityId", "label"],
    "static_widget": ["id", "entity_id", "label", "last_update"],
    "template_widgets": ["id", "template", "last_update"],
    "qs_tiles": ["id", "tileId", "entityId", "label"],
    "favorites": ["id", "position"],
    "favorite_cache": ["id", "friendly_name"],
}
HA_37 = {
    "authentication_list": ["host", "username", "password"],
    "notification_history": ["id", "received", "message", "data", "source"],
    "sensors": ["id", "name", "type", "state", "last_sent_state"],
    "button_widgets": ["id", "domain", "service", "service_data", "label"],
    "camera_widgets": ["id", "entity_id"],
    "media_player_controls_widgets": ["id", "entity_id", "label"],
    "static_widget": ["id", "entity_id", "label", "last_update"],
    "template_widgets": ["id", "template", "last_update"],
    "qs_tiles": ["id", "tile_id", "entity_id", "label"],
    "favorites": ["id", "position"],
    "favorite_cache": ["id", "friendly_name"],
}
SRV = ["id", "_name", "external_url", "internal_url", "cloud_url", "webhook_id", "access_token", "refresh_token", "token_expiration"]
HA_38 = {**HA_37, "notification_history": HA_37["notification_history"] + ["server_id"], "servers": SRV}
HA_39 = {**HA_38, "servers": SRV + ["user_id", "user_name"]}
FIXED = {
    "newpipe": {6: {**NP_BASE, "playlists": ["uid", "name", "thumbnail_url"]},
                7: {**NP_BASE, "playlists": ["uid", "name", "thumbnail_stream_id"]},
                8: {**NP_BASE, "playlists": ["uid", "name", "thumbnail_stream_id"]}},
    "tusky": {24: TU_24, 25: {**TU_24, "DraftEntity": DRAFT},
              26: {k: v for k, v in {**TU_24, "DraftEntity": DRAFT}.items() if k != "TootEntity"},
              48: TU_48, 49: TU_49, 50: TU_49},
    "homeassistant": {36: HA_36, 37: HA_37, 38: HA_38, 39: HA_39, 40: HA_39},
}

INTERNAL = {"room_master_table", "sqlite_sequence", "android_metadata"}


def cols(app, v):
    d = json.loads((ROOM / app / "schemas" / f"{v}.json").read_text(encoding="utf-8"))["database"]
    return {e["tableName"]: {f["columnName"]: f["affinity"] for f in e["fields"]} for e in d["entities"] if e["tableName"] not in INTERNAL}


for (app, dbname), pairs in TRUTH.items():
    for n, body in pairs.items():
        a, b = cols(app, n), cols(app, n + 1)
        # consistency check: labels must explain exactly the raw name differences
        exp_t_rm, exp_t_add, exp_c_rm, exp_c_add = set(a) - set(b), set(b) - set(a), set(), set()
        tmap = {t: t for t in a}
        for c in body["changes"]:
            if c["kind"] == "table_renamed": tmap[c["table"]] = c["new_table"]
        for t in a:
            if tmap[t] in b:
                exp_c_rm |= {(t, c) for c in set(a[t]) - set(b[tmap[t]])}
                exp_c_add |= {(t, c) for c in set(b[tmap[t]]) - set(a[t])}
        got_t_rm, got_t_add, got_c_rm, got_c_add = set(), set(), set(), set()
        for c in body["changes"]:
            k, t = c["kind"], c["table"]
            if k == "table_added": got_t_add.add(t)
            elif k == "table_removed": got_t_rm.add(t)
            elif k == "table_renamed": got_t_rm.add(t); got_t_add.add(c["new_table"])
            elif k == "column_added": got_c_add.add((t, c["column"])); assert b[tmap.get(t, t)][c["column"]] == c["new_type"], c
            elif k == "column_removed": got_c_rm.add((t, c["column"])); assert a[t][c["column"]] == c["old_type"], c
            elif k == "column_renamed":
                got_c_rm.add((t, c["column"])); got_c_add.add((t, c["new_column"]))
                assert a[t][c["column"]] == c["old_type"] and b[tmap[t]][c["new_column"]] == c["new_type"], c
                assert c.get("new_table", t) == tmap[t], c
        # new-table columns of table_added are implied; column adds keyed by old table name
        assert (got_t_rm, got_t_add) == (exp_t_rm, exp_t_add), (app, n, got_t_rm ^ exp_t_rm, got_t_add ^ exp_t_add)
        assert (got_c_rm, got_c_add) == (exp_c_rm, exp_c_add), (app, n, got_c_rm ^ exp_c_rm, got_c_add ^ exp_c_add)
        out = {"app": app, "old": n, "new": n + 1, "db": dbname, "changes": body["changes"],
               "index_changes": body.get("index_changes", [])}
        for k in ("constraint_changes", "notes"):
            if k in body: out[k] = body[k]
        (ROOM / app / f"truth_{n}_{n + 1}.json").write_text(json.dumps(out, indent=1), encoding="utf-8")
        print(app, n, n + 1, len(body["changes"]))

    stem = dbname[:-3]
    for v, sel in FIXED[app].items():
        a = cols(app, v)
        q = []
        for t, cs in sel.items():
            assert all(c in a[t] for c in cs), (app, v, t, set(cs) - set(a[t]))
            q.append({"id": f"{stem}.{t}", "db": dbname, "table": t, "columns": cs})
        (ROOM / app / f"fixed_queries_{v}.json").write_text(json.dumps(q, indent=1), encoding="utf-8")
