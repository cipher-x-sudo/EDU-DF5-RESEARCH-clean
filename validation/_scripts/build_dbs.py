"""Build one SQLite DB per Room schema JSON, with exactly one synthetic row per table.
Usage: python -I build_dbs.py <room_dir>   (expects <room_dir>/<app>/schemas/<N>.json)
"""
import json, sqlite3, sys
from pathlib import Path

DBNAMES = {"newpipe": "newpipe.db", "tusky": "tuskyDB.db", "homeassistant": "HomeAssistantDB.db"}


def value_for(field, table, n):
    a = (field.get("affinity") or "TEXT").upper()
    if a == "INTEGER":
        return 1
    if a == "REAL":
        return 1.5
    if a == "BLOB":
        return b"SYNTHETIC"
    return f"SYNTHETIC_{table}_{field['columnName']}"


def build(schema_path, out_db):
    db = json.loads(schema_path.read_text(encoding="utf-8"))["database"]
    out_db.parent.mkdir(parents=True, exist_ok=True)
    if out_db.exists():
        out_db.unlink()
    con = sqlite3.connect(out_db)
    con.execute("PRAGMA foreign_keys=OFF")  # synthetic rows cannot satisfy every FK chain
    notes = []
    for e in db["entities"]:
        t = e["tableName"]
        try:
            con.execute(e["createSql"].replace("${TABLE_NAME}", t))
            for ix in e.get("indices", []):
                con.execute(ix["createSql"].replace("${TABLE_NAME}", t))
        except sqlite3.Error as ex:
            notes.append(f"skip {t}: {ex}")
            continue
        if "ftsVersion" in e:
            notes.append(f"FTS table {t}")
        cols = [f["columnName"] for f in e["fields"]]
        vals = [value_for(f, t, 1) for f in e["fields"]]
        con.execute(f"INSERT INTO `{t}` ({','.join('`'+c+'`' for c in cols)}) VALUES ({','.join('?'*len(cols))})", vals)
    for v in db.get("views", []):
        try:
            con.execute(f"CREATE VIEW `{v['viewName']}` AS {v['createSql'].replace('${VIEW_NAME}', v['viewName'])}")
        except sqlite3.Error as ex:
            notes.append(f"skip view {v['viewName']}: {ex}")
    for q in db.get("setupQueries", []):
        con.execute(q)  # room_master_table + identity hash, as Room itself writes it
    con.execute(f"PRAGMA user_version={db['version']}")
    con.commit()
    # self-check: every entity table has exactly one row
    for e in db["entities"]:
        n = con.execute(f"SELECT count(*) FROM `{e['tableName']}`").fetchone()[0]
        assert n == 1, (out_db, e["tableName"], n)
    con.close()
    return notes


if __name__ == "__main__":
    room = Path(sys.argv[1])
    for app, dbname in DBNAMES.items():
        for sp in sorted((room / app / "schemas").glob("*.json"), key=lambda p: int(p.stem)):
            notes = build(sp, room / app / f"v{sp.stem}" / "databases" / dbname)
            print(app, sp.stem, dbname, notes or "ok")
