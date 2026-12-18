#!/usr/bin/env python3
"""Schema-drift-aware anti-forensic trace detection for Android file-wiping apps.

Standard library only. Every run (one app version) lives in cases/<RUN>/.
Typical flow for one app (old = v1, updated = v2):

  python dfx.py testfiles appA_v1                 # create + push test files, record hashes
  (wipe the test files with the app on the emulator)
  python dfx.py acquire  appA_v1 com.example.wiper [--full]   # --full: every app's data too
  python dfx.py traces   appA_v1                  # wipe outcome + traces of the wiped files
  python dfx.py schema   appA_v1
  python dfx.py genqueries appA_v1                # "fixed" queries written for v1
  ... repeat testfiles/acquire/traces/schema for appA_v2 ...
  python dfx.py diff     appA_v1 appA_v2
  python dfx.py query    appA_v2 --queries cases/appA_v1/queries.json --diff diffs/appA_v1__appA_v2.json
  python dfx.py report   appA_v2

  python dfx.py selftest                          # offline check on sample v1/v2 databases
"""
import argparse, csv, datetime as dt, difflib, hashlib, json, os, random, re, shutil
import sqlite3, subprocess, sys, tarfile, tempfile, time
from pathlib import Path

DEVICE_DIR = "/sdcard/Documents/DF_Test"  # pilot runs used /sdcard/Download, which MuMu maps to a Windows host folder
SQLITE_MAGIC = b"SQLite format 3\x00"
KINDS = {  # header/footer so PhotoRec/Scalpel can carve the files
    "jpg": (b"\xff\xd8\xff\xe0\x00\x10JFIF\x00\x01\x01\x00\x00\x01\x00\x01\x00\x00", b"\xff\xd9"),
    "pdf": (b"%PDF-1.4\n", b"\n%%EOF\n"),
    "doc": (b"\xd0\xcf\x11\xe0\xa1\xb1\x1a\xe1", b""),
    "txt": (b"", b""),
}
BLOCK = 4096
RENAME_THRESHOLD = 0.6  # rename-matching score cut-off; `diff --threshold` overrides it
REAL_SOURCES = {"realjpg": ("work/device_fill/DCIM/Camera", ".jpg"), "realpdf": ("work/device_fill_more/Download", ".pdf")}
TRACE_HINT = re.compile(r"path|file|name|uri|time|date|size|wipe|shred|delet|eras|histor|log|task|hash", re.I)


# ---------------------------------------------------------------- helpers
def die(msg):
    sys.exit(f"error: {msg}")

def sha256(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()

def adb(serial, *args, check=True):
    r = subprocess.run(["adb", "-s", serial, *args], capture_output=True)
    out = r.stdout.decode("utf-8", "replace")
    if check and r.returncode:
        die(f"adb {' '.join(args)} failed: {r.stderr.decode('utf-8', 'replace').strip()}")
    return out

def case_dir(a, run):
    return Path(a.root) / "cases" / run

def write_csv(path, rows, header):
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(header)
        w.writerows(rows)

def read_csv(path):
    with open(path, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))

def q_ident(s):
    return '"' + s.replace('"', '""') + '"'

def is_sqlite(p):
    try:
        with open(p, "rb") as f:
            return f.read(16) == SQLITE_MAGIC
    except OSError:
        return False

def sqlite_files(root):
    return sorted(p for p in Path(root).rglob("*") if p.is_file() and is_sqlite(p))

def open_copy(db, tmp):
    """Open a temp copy (with -wal/-journal) so the evidence file is never modified."""
    dst = Path(tmp) / db.name
    for suf in ("", "-wal", "-journal"):
        src = Path(str(db) + suf)
        if src.exists():
            shutil.copy2(src, str(dst) + suf)
    return sqlite3.connect(dst)

def epoch_to_iso(v):
    if isinstance(v, int) and not isinstance(v, bool):
        if 946684800 <= v <= 4102444800:            # seconds, 2000..2100
            return dt.datetime.fromtimestamp(v, dt.timezone.utc).isoformat()
        if 946684800000 <= v <= 4102444800000:      # milliseconds
            return dt.datetime.fromtimestamp(v / 1000, dt.timezone.utc).isoformat()
    return None


# ---------------------------------------------------------------- 1. test files
def make_body(kind, marker, size):
    head, tail = KINDS[kind]
    if kind == "txt":
        line = f"{marker} confidential test record\n".encode()
        return (line * (size // len(line) + 1))[:size]
    # marker at the start of every 4 KB block so carved fragments stay attributable
    m = marker.encode()
    blocks = b"".join(m + os.urandom(BLOCK - len(m)) for _ in range(size // BLOCK))
    return head + blocks + tail

def real_body(a, kind, marker):
    """A real camera JPEG / real PDF with one marker appended after its end (decoders ignore trailing bytes)."""
    folder, ext = REAL_SOURCES[kind]
    files = sorted(p for p in (Path(a.root) / folder).glob(f"*{ext}") if p.stat().st_size <= 600 * 1024)
    if not files:
        die(f"no real {ext} source files in {folder}")
    src = random.Random(a.run + kind).choice(files)
    return src.read_bytes() + b"\n" + marker.encode() + b"\n", src.name

def cmd_testfiles(a):
    case = case_dir(a, a.run)
    local = case / "testfiles"
    if local.exists():
        die(f"{local} already exists; use a new run name")
    local.mkdir(parents=True)
    tdir = a.dir
    adb(a.serial, "shell", f"mkdir -p {tdir}")
    left = adb(a.serial, "shell", f"ls {tdir}").split()
    if left:
        print(f"warning: {tdir} already holds {len(left)} file(s); restore a clean snapshot for a fair run")
    lower = "/data/media/0/" + tdir.removeprefix("/sdcard/")
    if adb(a.serial, "shell", f"stat -c %d {lower}").strip() != adb(a.serial, "shell", "stat -c %d /data").strip():
        die(f"{tdir} is not on the /data ext4 filesystem (emulator shared folder?); raw block checks would be meaningless")
    rows = []
    plan = [(k, i) for k in KINDS for i in (1, 2)] + ([("realjpg", 1), ("realpdf", 1)] if a.real else [])
    for kind, i in plan:
        ext = REAL_SOURCES[kind][1][1:] if kind in REAL_SOURCES else kind
        name = f"DF_{a.run}_{kind}{i}.{ext}"
        marker = f"DFMARK-{a.run}-{kind}{i}-"
        p = local / name
        source = "synthetic"
        if kind in REAL_SOURCES:
            body, source = real_body(a, kind, marker)
        else:
            body = make_body(kind, marker, random.choice([32, 64, 128, 256]) * 1024)
        p.write_bytes(body)
        dev = f"{tdir}/{name}"
        adb(a.serial, "push", str(p), dev)
        adb(a.serial, "shell", f"am broadcast -a android.intent.action.MEDIA_SCANNER_SCAN_FILE -d file://{dev}", check=False)
        stat = adb(a.serial, "shell", f"stat -c '%s|%Y' {dev}").strip().split("|")
        dev_hash = adb(a.serial, "shell", f"sha256sum {dev}").split()[0]
        local_hash = sha256(p)
        if dev_hash != local_hash:
            die(f"hash mismatch after push for {name}")
        rows.append([name, dev, stat[0], stat[1], dt.datetime.fromtimestamp(int(stat[1]), dt.timezone.utc).isoformat(),
                     local_hash, marker, kind, source])
    # physical ext4 blocks of each file, so the same blocks can be re-read after the wipe (rawscan)
    flush_caches(a)
    dev = data_blockdev(a)
    for r in rows:
        ino = int(adb(a.serial, "shell", f"stat -c %i /data/media/0/{r[1].removeprefix('/sdcard/')}").strip())
        r += [ino, ";".join(f"{l}:{p}:{n}" for l, p, n in ext4_extents(a, dev, ino))]
    write_csv(case / "manifest.csv", rows, ["name", "device_path", "size", "device_mtime", "device_mtime_iso", "sha256",
                                            "marker", "kind", "source", "inode", "extents"])
    print(f"pushed {len(rows)} test files to {tdir}; manifest: {case / 'manifest.csv'}")
    print("now wipe these files with the app, then run: acquire")


# ---------------------------------------------------------------- raw partition access (ext4, root)
u16 = lambda b, o: int.from_bytes(b[o:o + 2], "little")
u32 = lambda b, o: int.from_bytes(b[o:o + 4], "little")

def data_blockdev(a):
    for line in adb(a.serial, "shell", "mount").splitlines():
        f = line.split()
        if len(f) > 4 and f[2] == "/data" and f[4] == "ext4":
            return f[0]
    die("no ext4 /data mount found (raw scan needs an unencrypted ext4 userdata)")

def flush_caches(a):
    """Write dirty pages, then drop caches: the block device has its own page cache, so without this a raw read
    after a filesystem write (or after an earlier full scan) returns stale blocks."""
    adb(a.serial, "shell", "sync; echo 3 > /proc/sys/vm/drop_caches")

def rawread(a, dev, block, count, bs=BLOCK):
    r = subprocess.run(["adb", "-s", a.serial, "exec-out", f"dd if={dev} bs={bs} skip={block} count={count} 2>/dev/null"],
                       capture_output=True)
    if len(r.stdout) != bs * count:
        die(f"short raw read at block {block} of {dev}")
    return r.stdout

def ext4_geometry(a, dev):
    sb = rawread(a, dev, 1, 1, 1024)
    if u16(sb, 0x38) != 0xEF53:
        die(f"{dev} is not ext4 (or is encrypted at block level)")
    big = u32(sb, 0x60) & 0x80
    return {"bsize": 1024 << u32(sb, 0x18), "ipg": u32(sb, 0x28), "isize": u16(sb, 0x58), "first": u32(sb, 0x14),
            "desc": u16(sb, 0xFE) if big else 32,
            "blocks": u32(sb, 0x04) | ((u32(sb, 0x150) << 32) if big else 0)}

def ext4_extents(a, dev, ino):
    """(logical, physical, length) block runs of an inode, read straight from the block device."""
    g = ext4_geometry(a, dev)
    bs = g["bsize"]
    grp, idx = divmod(ino - 1, g["ipg"])
    off = grp * g["desc"]
    d = rawread(a, dev, g["first"] + 1 + off // bs, 1, bs)[off % bs:off % bs + g["desc"]]
    itab = u32(d, 0x08) | ((u32(d, 0x28) << 32) if g["desc"] >= 64 else 0)
    ioff = idx * g["isize"]
    inode = rawread(a, dev, itab + ioff // bs, 1, bs)[ioff % bs:ioff % bs + g["isize"]]
    if not u32(inode, 0x20) & 0x80000:
        die(f"inode {ino} does not use extents")
    out = []
    def walk(node):
        if u16(node, 0) != 0xF30A:
            die(f"bad extent header in inode {ino}")
        for k in range(u16(node, 2)):
            e = node[12 + 12 * k:24 + 12 * k]
            if u16(node, 6) == 0:
                n = u16(e, 4)
                out.append((u32(e, 0), (u16(e, 6) << 32) | u32(e, 8), n - 32768 if n > 32768 else n))
            else:
                walk(rawread(a, dev, (u16(e, 8) << 32) | u32(e, 4), 1, bs))
    walk(inode[0x28:0x28 + 60])
    return sorted(out)

def cmd_rawscan(a):
    """Re-read each test file's original ext4 blocks (and, with --full, the whole filesystem) for its markers."""
    case = case_dir(a, a.run)
    manifest = read_csv(case / "manifest.csv")
    if "extents" not in manifest[0]:
        die("manifest has no extents (run made before rawscan support)")
    if adb(a.serial, "shell", "whoami").strip() != "root":
        die("adb shell is not root")
    flush_caches(a)
    dev = data_blockdev(a)
    crypto = {k: adb(a.serial, "shell", f"getprop {k}").strip() for k in ("ro.crypto.state", "ro.crypto.type")}
    rows = []
    for r in manifest:
        runs = [tuple(map(int, x.split(":"))) for x in r["extents"].split(";") if x]
        data = b"".join(rawread(a, dev, p, n) for _, p, n in runs)[:int(r["size"])]
        orig = (case / "testfiles" / r["name"]).read_bytes()
        nb = max(len(orig) // BLOCK, 1)
        same = sum(orig[i * BLOCK:(i + 1) * BLOCK] == data[i * BLOCK:(i + 1) * BLOCK] for i in range(nb))
        rows.append([r["name"], r["kind"], sum(n for _, _, n in runs), orig.count(r["marker"].encode()),
                     data.count(r["marker"].encode()), f"{100 * same / nb:.1f}"])
    hdr = ["test_file", "kind", "blocks", "markers_in_original", "markers_in_original_blocks", "percent_original_blocks_intact"]
    if a.full:
        g = ext4_geometry(a, dev)
        chunks = -(-g["blocks"] * g["bsize"] // (4 << 20))
        pats = " ".join(f"-e {r['marker']}" for r in manifest)
        t0 = time.time()
        out = adb(a.serial, "shell", f"dd if={dev} bs=4194304 count={chunks} 2>/dev/null | strings -n 12 | "
                                     f"grep -o -F {pats} | sort | uniq -c", check=False)
        counts = {m: int(c) for c, m in (l.split() for l in out.splitlines() if l.strip())}
        for row, r in zip(rows, manifest):
            row.append(counts.get(r["marker"], 0))
        hdr.append("markers_whole_filesystem")
        crypto["full_scan_bytes"], crypto["full_scan_seconds"] = chunks * (4 << 20), round(time.time() - t0)
    out = case / "analysis" / f"rawscan_{a.label}.csv"
    write_csv(out, rows, hdr)
    meta = {"label": a.label, "device": dev, "utc": dt.datetime.now(dt.timezone.utc).isoformat(), **crypto}
    (case / "analysis" / f"rawscan_{a.label}.json").write_text(json.dumps(meta, indent=2), encoding="utf-8")
    print(f"rawscan {a.label}: " + ", ".join(f"{x[0].split('_')[-1]}={x[4]}" + (f"/{x[6]}" if a.full else "") for x in rows))


# ---------------------------------------------------------------- 2. acquisition
UNSAFE = re.compile(r'[<>:"|?*\\]')

def extract_tar(tar_path, dest):
    """Extract regular files only, with Windows-safe names and original mtimes."""
    renamed = 0
    with tarfile.open(tar_path) as t:
        for m in t:
            if not (m.isfile() or m.isdir()):
                continue
            raw = [p for p in m.name.split("/") if p not in ("", ".", "..")]
            parts = [UNSAFE.sub("_", p) for p in raw]
            if not parts:
                continue
            renamed += parts != raw
            p = dest.joinpath(*parts)
            if m.isdir():
                p.mkdir(parents=True, exist_ok=True)
                continue
            try:
                p.parent.mkdir(parents=True, exist_ok=True)
                with t.extractfile(m) as src, open(p, "wb") as f:
                    shutil.copyfileobj(src, f)
                os.utime(p, (m.mtime, m.mtime))
            except OSError as e:  # e.g. Windows path > 260 chars; the file stays inside the hashed tar
                with open(dest.parent / "extract_skipped.txt", "a", encoding="utf-8") as log:
                    log.write(f"{tar_path.name}\t{m.name}\t{e}\n")
    return renamed

def pull_tar(a, name, tar_args, acq):
    tmp = f"/data/local/tmp/df_{name}.tar"
    out = adb(a.serial, "shell", f"tar -cf {tmp} {tar_args} 2>/dev/null; sha256sum {tmp}")
    dev_hash = out.split()[0]
    local = acq / f"{name}.tar"
    adb(a.serial, "pull", tmp, str(local))
    adb(a.serial, "shell", f"rm -f {tmp}")
    if sha256(local) != dev_hash:
        die(f"{name}.tar hash differs between device and workstation")
    renamed = extract_tar(local, acq / name)
    return dev_hash, renamed

def cmd_acquire(a):
    case = case_dir(a, a.run)
    acq = case / "acquisition"
    if acq.exists():
        die(f"{acq} already exists; evidence is never overwritten")
    if adb(a.serial, "shell", "whoami").strip() != "root":
        die("adb shell is not root: run `adb root`, then reconnect (adb connect 127.0.0.1:16384)")
    pkg = a.package
    if f"package:{pkg}" not in adb(a.serial, "shell", "pm list packages").split():
        print(f"warning: {pkg} is not installed (uninstalled apps leave fewer traces; continuing)")
    acq.mkdir(parents=True)
    started = dt.datetime.now(dt.timezone.utc).isoformat()
    custody = {}
    # a free-space eraser can leave tens of GB of random fill in its cache; copying it would fill the guest
    # (ext18up_r1 incident). Its names and sizes stay in app_listing.txt; only the file contents are skipped.
    cache_kb = int((adb(a.serial, "shell", f"du -sk /data/data/{pkg}/cache 2>/dev/null", check=False).split() or ["0"])[0])
    excl = f'--exclude="data/data/{pkg}/cache/*" ' if cache_kb > (1 << 20) else ""
    custody["app.tar"], r1 = pull_tar(a, "app", f"-C / {excl}data/data/{pkg} data/user_de/0/{pkg}", acq)
    custody["sdcard.tar"], r2 = pull_tar(a, "sdcard", "-C /storage/emulated/0 " + " ".join(a.sdcard), acq)
    # MediaStore keeps paths of indexed files, including ones the wiper removed
    custody["mediastore.tar"], r3 = pull_tar(a, "mediastore", "-C / $(cd / && ls -d data/data/*providers.media*/databases)", acq)
    r2 += r3
    if a.full:  # every app's private data, so traces in other apps (gallery DBs, chat caches) are scanned too
        custody["alldata.tar"], r4 = pull_tar(a, "alldata", "-C / data/data data/user_de/0", acq)
        r2 += r4
    # tar drops directory sizes; an inflated directory shows mass file creation/deletion (file-table filling)
    (acq / "app_listing.txt").write_text(adb(a.serial, "shell", f"ls -laR /data/data/{pkg} /data/user_de/0/{pkg}", check=False), encoding="utf-8")
    (acq / "logcat.txt").write_text(adb(a.serial, "logcat", "-d", "-v", "threadtime", check=False), encoding="utf-8")
    (acq / "package.txt").write_text(adb(a.serial, "shell", f"dumpsys package {pkg}", check=False), encoding="utf-8")
    (acq / "usagestats.txt").write_text(adb(a.serial, "shell", "dumpsys usagestats", check=False), encoding="utf-8")
    props = {k: adb(a.serial, "shell", f"getprop {k}").strip() for k in (
        "ro.product.model", "ro.build.version.release", "ro.build.version.sdk",
        "ro.build.fingerprint", "ro.build.version.security_patch", "persist.sys.timezone")}
    props["tz_offset"] = adb(a.serial, "shell", "date +%z").strip()
    info = {"run": a.run, "package": pkg, "serial": a.serial, "acquired_utc": started,
            "device_tar_sha256": custody, "renamed_unsafe_names": r1 + r2, "sdcard_paths": a.sdcard, "props": props,
            "app_cache_kb": cache_kb, "app_cache_contents_excluded": bool(excl)}
    (acq / "device.json").write_text(json.dumps(info, indent=2), encoding="utf-8")
    rows = [[str(p.relative_to(acq)), p.stat().st_size, sha256(p)] for p in sorted(acq.rglob("*")) if p.is_file()]
    write_csv(case / "hashes.csv", rows, ["file", "size", "sha256"])
    print(f"acquired {len(rows)} files into {acq}; hashes: {case / 'hashes.csv'}")


# ---------------------------------------------------------------- 3. wipe outcome + traces
def overwrite_pattern(data):
    if not data:
        return "empty"
    if data.count(data[:1]) == len(data):
        return f"constant 0x{data[0]:02x}"
    return "mixed/random"

def cmd_traces(a):
    case = case_dir(a, a.run)
    acq = case / "acquisition"
    manifest = read_csv(case / "manifest.csv")
    status = []
    for r in manifest:
        rel = r["device_path"].removeprefix("/sdcard/")
        p = acq / "sdcard" / Path(rel)
        orig = case / "testfiles" / r["name"]
        if not p.exists():
            status.append([r["name"], "removed", "", "", ""])
            continue
        cur = p.read_bytes()
        if sha256(p) == r["sha256"]:
            status.append([r["name"], "intact (not wiped)", len(cur), "100", ""])
            continue
        o = orig.read_bytes()
        n = max(len(o) // BLOCK, 1)
        same = sum(o[i * BLOCK:(i + 1) * BLOCK] == cur[i * BLOCK:(i + 1) * BLOCK] for i in range(n))
        status.append([r["name"], "overwritten in place", len(cur), f"{100 * same / n:.1f}", overwrite_pattern(cur)])
    write_csv(case / "analysis" / "wipe_status.csv", status,
              ["test_file", "status", "current_size", "percent_original_blocks", "overwrite_pattern"])

    # files in the test folder that we did not create: renamed/truncated leftovers of the wipe
    tdir = str(Path(manifest[0]["device_path"]).parent).replace("\\", "/")
    test_dir = acq / "sdcard" / Path(tdir.removeprefix("/sdcard/"))
    known = {r["name"] for r in manifest}
    unknown = [[p.name, p.stat().st_size, dt.datetime.fromtimestamp(p.stat().st_mtime, dt.timezone.utc).isoformat(),
                overwrite_pattern(p.read_bytes()[:1 << 20])]
               for p in sorted(test_dir.glob("*")) if p.is_file() and p.name not in known] if test_dir.exists() else []
    # DF_<other run>_* files are earlier runs' test files the wiper kept in place, not residue of this run
    residue = [u for u in unknown if not u[0].startswith("DF_")]
    write_csv(case / "analysis" / "residue.csv", residue, ["file", "size", "mtime_utc", "content"])
    write_csv(case / "analysis" / "leftover_other_runs.csv", [u for u in unknown if u[0].startswith("DF_")],
              ["file", "size", "mtime_utc", "content"])
    if residue:
        print(f"wipe residue: {len(residue)} unknown file(s) left in {tdir} (renamed leftovers)")

    # raw byte search, so deleted SQLite records (free pages, WAL) are found too
    pats = []
    for r in manifest:
        for label, s in (("name", r["name"]), ("marker", r["marker"])):
            pats.append((r["name"], label, "utf8", s.encode()))
            pats.append((r["name"], label, "utf16le", s.encode("utf-16-le")))
    test_names = {r["name"] for r in manifest}
    hits = []
    for p in sorted(acq.rglob("*")):
        if not p.is_file() or p.suffix == ".tar":
            continue
        rel = p.relative_to(acq)
        if p.name in test_names and rel.parts[0] == "sdcard":
            continue  # the test file itself, covered by wipe_status
        data = p.read_bytes()
        kind = ("sqlite" if data[:16] == SQLITE_MAGIC else "sqlite-wal" if p.name.endswith("-wal")
                else "sqlite-journal" if p.name.endswith("-journal") else "shared_prefs" if "shared_prefs" in rel.parts
                else "log" if p.suffix in (".txt", ".log") else "file")
        for test, label, enc, pat in pats:
            n = data.count(pat)
            if n:
                hits.append([test, str(rel), kind, label, enc, n, data.find(pat)])
    write_csv(case / "analysis" / "traces.csv", hits,
              ["test_file", "evidence_file", "evidence_type", "matched", "encoding", "count", "first_offset"])
    traced = {h[0] for h in hits}
    print(f"wipe outcome: {', '.join(s[1] for s in status)}")
    print(f"{len(hits)} trace hits; {len(traced)}/{len(manifest)} test files leave a trace")


def cmd_sources(a):
    """Per trace source: how many test files it covers and how many occurrences (for control vs wiper tables)."""
    case = case_dir(a, a.run)
    acq, an = case / "acquisition", case / "analysis"
    manifest = read_csv(case / "manifest.csv")
    names = [r["name"] for r in manifest]
    hits = read_csv(an / "traces.csv")
    info = json.loads((acq / "device.json").read_text(encoding="utf-8"))
    pkg = info["package"]
    live = {}
    for db in (acq / "mediastore").rglob("external.db"):
        with tempfile.TemporaryDirectory() as tmp:
            con = open_copy(db, tmp)
            try:
                for n in names:
                    live[n] = live.get(n, 0) + con.execute("SELECT count(*) FROM files WHERE _display_name=? OR _data LIKE ?",
                                                           (n, "%/" + n)).fetchone()[0]
            finally:
                con.close()
    def by(pred):
        sel = [h for h in hits if pred(h)]
        return len({h["test_file"] for h in sel}), sum(int(h["count"]) for h in sel)
    ms = lambda h: h["evidence_file"].startswith("mediastore")
    rows = [["mediastore_live_row", sum(1 for n in names if live.get(n)), sum(live.values())],
            ["mediastore_deleted_or_wal_only", *by(lambda h: ms(h) and not live.get(h["test_file"]))],
            ["mediastore_any_bytes", *by(ms)],
            ["logcat", *by(lambda h: h["evidence_file"] == "logcat.txt")],
            ["app_private_data", *by(lambda h: h["evidence_file"].startswith("app"))],
            ["other_sdcard_files", *by(lambda h: h["evidence_file"].startswith("sdcard"))],
            ["other_apps_data(--full)", *by(lambda h: h["evidence_file"].startswith("alldata"))]]
    res = read_csv(an / "residue.csv") if (an / "residue.csv").exists() else []
    rows.append(["residue_files_in_test_folder", "", len(res)])
    listing = acq / "app_listing.txt"
    sizes = [int(f[4]) for f in (l.split() for l in listing.read_text(encoding="utf-8", errors="replace").splitlines())
             if len(f) > 4 and f[0].startswith("d") and f[4].isdigit()] if listing.exists() else []
    rows.append(["app_max_directory_inode_bytes", "", max(sizes) if sizes else ""])
    off = info["props"].get("tz_offset", "+0500")  # runs before tz capture: device was Asia/Karachi
    tz = dt.timezone(dt.timedelta(hours=int(off[:3]), minutes=int(off[0] + off[3:])))
    start = min(int(r["device_mtime"]) for r in manifest)
    ev = 0
    for m in re.finditer(r'time="([^"]+)" type=(ACTIVITY_RESUMED|FOREGROUND_SERVICE_START) package=(\S+)',
                         (acq / "usagestats.txt").read_text(encoding="utf-8", errors="replace")):
        if m.group(3) == pkg and dt.datetime.strptime(m.group(1), "%Y-%m-%d %H:%M:%S").replace(tzinfo=tz).timestamp() >= start:
            ev += 1
    rows.append(["usagestats_app_events_since_push", "", ev])
    for f in sorted(an.glob("rawscan_*.csv")):
        rs = read_csv(f)
        for col in ("markers_in_original_blocks", "markers_whole_filesystem"):
            if col in rs[0]:
                rows.append([f"{f.stem}:{col}", sum(1 for r in rs if int(r[col])), sum(int(r[col]) for r in rs)])
    write_csv(an / "sources.csv", rows, ["source", "test_files_with_trace", "occurrences"])
    print(f"{a.run}: " + "; ".join(f"{r[0]}={r[1]}/{r[2]}" for r in rows))


# ---------------------------------------------------------------- 4. schema extraction
def db_schema(db):
    with tempfile.TemporaryDirectory() as tmp:
        con = open_copy(db, tmp)
        try:
            names = [r[0] for r in con.execute(
                "SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%' ORDER BY name")]
            return {t: {c[1]: c[2] for c in con.execute(f"PRAGMA table_info({q_ident(t)})")} for t in names}
        finally:
            con.close()

def schema_of(root):
    snap = {}
    for db in sqlite_files(root):
        try:
            snap[db.name] = {"path": str(db.relative_to(root)), "tables": db_schema(db)}
        except sqlite3.DatabaseError as e:
            snap[db.name] = {"path": str(db.relative_to(root)), "error": str(e), "tables": {}}
    return snap

def cmd_schema(a):
    case = case_dir(a, a.run)
    snap = schema_of(case / "acquisition" / "app")
    out = case / "analysis" / "schema.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(snap, indent=2), encoding="utf-8")
    print(f"{len(snap)} databases, {sum(len(d['tables']) for d in snap.values())} tables -> {out}")


# ---------------------------------------------------------------- 5. schema diff
def norm(s):
    return re.sub(r"[^a-z0-9]", "", s.lower())

def name_sim(a, b):
    a, b = norm(a), norm(b)
    if a == b:
        return 1.0
    if min(len(a), len(b)) >= 3 and (a in b or b in a):
        return 0.9
    return difflib.SequenceMatcher(None, a, b).ratio()

def affinity(t):  # SQLite type-affinity rules
    t = t.upper()
    if "INT" in t: return "INTEGER"
    if any(k in t for k in ("CHAR", "CLOB", "TEXT")): return "TEXT"
    if "BLOB" in t or not t: return "BLOB"
    if any(k in t for k in ("REAL", "FLOA", "DOUB")): return "REAL"
    return "NUMERIC"

def pair(old, new, score, thr):
    """Greedy best-first one-to-one matching of removed vs added names."""
    m = {}
    for s, o, n in sorted(((score(o, n), o, n) for o in old for n in new), reverse=True):
        if s < thr:
            break
        if o not in m and n not in m.values():
            m[o] = n
    return m

def diff_columns(oc, nc):
    common = [c for c in oc if c in nc]
    rem = [c for c in oc if c not in nc]
    add = [c for c in nc if c not in oc]
    sc = lambda o, n: 0 if oc[o] and nc[n] and affinity(oc[o]) != affinity(nc[n]) else name_sim(o, n)
    ren = pair(rem, add, sc, RENAME_THRESHOLD)
    return {"columns_renamed": ren,
            "columns_removed": [c for c in rem if c not in ren],
            "columns_added": [c for c in add if c not in ren.values()],
            "type_changed": {c: [oc[c], nc[c]] for c in common if oc[c] != nc[c]}}

def diff_db(old, new):
    common = [t for t in old if t in new]
    rem = [t for t in old if t not in new]
    add = [t for t in new if t not in old]
    def tsc(o, n):
        d = diff_columns(old[o], new[n])
        kept = len(set(old[o]) & set(new[n])) + len(d["columns_renamed"])
        return 0.4 * name_sim(o, n) + 0.6 * kept / max(len(old[o]), len(new[n]), 1)
    ren = pair(rem, add, tsc, RENAME_THRESHOLD)
    tables = {t: {"new_name": t, **diff_columns(old[t], new[t])} for t in common}
    tables.update({o: {"new_name": n, **diff_columns(old[o], new[n])} for o, n in ren.items()})
    return {"tables_renamed": ren,
            "tables_removed": [t for t in rem if t not in ren],
            "tables_added": [t for t in add if t not in ren.values()],
            "tables": tables}

def diff_snapshots(s1, s2):
    return {"dbs": {d: diff_db(s1[d]["tables"], s2[d]["tables"]) for d in s1 if d in s2},
            "dbs_removed": [d for d in s1 if d not in s2],
            "dbs_added": [d for d in s2 if d not in s1]}

def diff_lines(diff):
    out = [f"database removed: {d}" for d in diff["dbs_removed"]] + [f"database added: {d}" for d in diff["dbs_added"]]
    for db, d in diff["dbs"].items():
        out += [f"[{db}] table renamed: {o} -> {n}" for o, n in d["tables_renamed"].items()]
        out += [f"[{db}] table removed: {t}" for t in d["tables_removed"]]
        out += [f"[{db}] table added: {t}" for t in d["tables_added"]]
        for t, c in d["tables"].items():
            out += [f"[{db}.{t}] column renamed: {o} -> {n}" for o, n in c["columns_renamed"].items()]
            out += [f"[{db}.{t}] column removed: {x}" for x in c["columns_removed"]]
            out += [f"[{db}.{t}] column added: {x}" for x in c["columns_added"]]
            out += [f"[{db}.{t}] type changed: {x} {v[0]} -> {v[1]}" for x, v in c["type_changed"].items()]
    return out

def cmd_diff(a):
    global RENAME_THRESHOLD
    RENAME_THRESHOLD = a.threshold
    s1 = json.loads((case_dir(a, a.old) / "analysis" / "schema.json").read_text(encoding="utf-8"))
    s2 = json.loads((case_dir(a, a.new) / "analysis" / "schema.json").read_text(encoding="utf-8"))
    diff = diff_snapshots(s1, s2)
    out = Path(a.root) / "diffs" / f"{a.old}__{a.new}.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(diff, indent=2), encoding="utf-8")
    lines = diff_lines(diff)
    print("\n".join(lines) or "no schema changes")
    print(f"{len(lines)} changes -> {out}")


# ---------------------------------------------------------------- 6. queries
def cmd_genqueries(a):
    """Write the 'fixed' queries an investigator would build for this version."""
    case = case_dir(a, a.run)
    snap = json.loads((case / "analysis" / "schema.json").read_text(encoding="utf-8"))
    qs = []
    for db, d in snap.items():
        for t, cols in d["tables"].items():
            if t == "android_metadata" or not (TRACE_HINT.search(t) or any(TRACE_HINT.search(c) for c in cols)):
                continue
            qs.append({"id": f"{Path(db).stem}.{t}", "db": db, "table": t, "columns": list(cols)})
    out = case / "queries.json"
    out.write_text(json.dumps(qs, indent=2), encoding="utf-8")
    print(f"{len(qs)} queries -> {out} (edit it to keep only forensically relevant tables)")

def adapt(q, diff):
    """Return (table, columns, notes) rewritten with the schema diff, table None if unmappable."""
    table, cols, notes = q["table"], list(q["columns"]), []
    d = (diff or {}).get("dbs", {}).get(q["db"])
    if not d:
        return table, cols, notes
    if table in d["tables_removed"]:
        return None, [], [f"table {table} removed in update"]
    t = d["tables"].get(table)
    if not t:
        return table, cols, notes
    if t["new_name"] != table:
        notes.append(f"table {table} -> {t['new_name']}")
    out = []
    for c in cols:
        if c in t["columns_removed"]:
            notes.append(f"column {c} removed")
        elif c in t["columns_renamed"]:
            notes.append(f"column {c} -> {t['columns_renamed'][c]}")
            out.append(t["columns_renamed"][c])
        else:
            out.append(c)
    for c in t["columns_added"]:
        if c not in out:
            notes.append(f"new column {c} added to query")
            out.append(c)
    if not out:
        return None, [], notes + ["no columns left"]
    return t["new_name"], out, notes

def run_select(db, table, cols):
    sql = f"SELECT {', '.join(map(q_ident, cols))} FROM {q_ident(table)}"
    if db is None:
        return sql, [], "database not found"
    with tempfile.TemporaryDirectory() as tmp:
        con = open_copy(db, tmp)
        try:
            return sql, con.execute(sql).fetchall(), None
        except sqlite3.Error as e:
            return sql, [], str(e)
        finally:
            con.close()

def run_queries(app_root, queries, diff, outdir):
    dbs = {p.name: p for p in sqlite_files(app_root)}
    results = []
    for q in queries:
        rec = {"id": q["id"]}
        for mode in ("fixed", "adaptive"):
            t0 = time.perf_counter()
            if mode == "fixed":
                table, cols, notes = q["table"], q["columns"], []
            else:
                table, cols, notes = adapt(q, diff)
            if table is None:
                rec[mode] = {"ok": False, "rows": 0, "fields": 0, "error": "unmappable", "notes": notes, "sql": None,
                             "seconds": time.perf_counter() - t0}
                continue
            db = dbs.get(q["db"])
            if mode == "adaptive" and (db is None or table not in db_schema(db)):
                db = next((p for p in dbs.values() if table in db_schema(p)), db)  # db file renamed/moved
                if db is not None and db.name != q["db"]:
                    notes.append(f"found in {db.name}")
            sql, rows, err = run_select(db, table, cols)
            rec[mode] = {"ok": err is None, "rows": len(rows), "fields": sum(v is not None for r in rows for v in r),
                         "error": err, "notes": notes, "sql": sql, "db": db.name if db else None,
                         "seconds": time.perf_counter() - t0}
            write_csv(outdir / f"{q['id']}_{mode}.csv", [[v.hex() if isinstance(v, bytes) else v for v in r] for r in rows], cols)
        results.append(rec)
    return results

def totals(results):
    t = {}
    for mode in ("fixed", "adaptive"):
        rs = [r[mode] for r in results]
        t[mode] = {"queries": len(rs), "succeeded": sum(r["ok"] for r in rs),
                   "success_rate": round(100 * sum(r["ok"] for r in rs) / max(len(rs), 1), 1),
                   "rows": sum(r["rows"] for r in rs), "fields": sum(r["fields"] for r in rs),
                   "seconds": round(sum(r["seconds"] for r in rs), 4)}
    return t

def cmd_query(a):
    case = case_dir(a, a.run)
    queries = json.loads(Path(a.queries).read_text(encoding="utf-8"))
    diff = json.loads(Path(a.diff).read_text(encoding="utf-8")) if a.diff else None
    outdir = case / "analysis" / "queries"
    results = run_queries(case / "acquisition" / "app", queries, diff, outdir)
    summary = {"queries_file": a.queries, "diff_file": a.diff, "results": results, "totals": totals(results)}
    (outdir / "summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    for r in results:
        f, ad = r["fixed"], r["adaptive"]
        print(f"{r['id']}: fixed {'OK' if f['ok'] else 'FAIL'} {f['rows']} rows | adaptive {'OK' if ad['ok'] else 'FAIL'} {ad['rows']} rows"
              + (f"  ({'; '.join(ad['notes'])})" if ad["notes"] else ""))
    print(comparison_table(summary["totals"]))


def comparison_table(t):
    f, a = t["fixed"], t["adaptive"]
    rows = [("Query success rate (%)", f["success_rate"], a["success_rate"]),
            ("Artifacts recovered (rows)", f["rows"], a["rows"]),
            ("Artifact fields (non-null values)", f["fields"], a["fields"]),
            ("Execution time (s)", f["seconds"], a["seconds"])]
    out = ["| Metric | Fixed queries | Schema-aware | Difference |", "|---|---|---|---|"]
    out += [f"| {m} | {x} | {y} | {round(y - x, 4):+} |" for m, x, y in rows]
    return "\n".join(out)


# ---------------------------------------------------------------- 7. report
def cmd_report(a):
    case = case_dir(a, a.run)
    acq, an = case / "acquisition", case / "analysis"
    info = json.loads((acq / "device.json").read_text(encoding="utf-8"))
    L = [f"# Forensic report: {a.run}", "",
         f"- Package: `{info['package']}`", f"- Acquired (UTC): {info['acquired_utc']}",
         *[f"- {k}: {v}" for k, v in info["props"].items()],
         f"- Report generated (UTC): {dt.datetime.now(dt.timezone.utc).isoformat()}", ""]

    pkg = (acq / "package.txt").read_text(encoding="utf-8", errors="replace")
    ver = re.findall(r"(versionName|versionCode|firstInstallTime|lastUpdateTime)=(\S+)", pkg)
    use = [l.strip() for l in (acq / "usagestats.txt").read_text(encoding="utf-8", errors="replace").splitlines()
           if info["package"] in l]
    L += ["## Evidence of tool execution", "", *[f"- {k}: {v}" for k, v in dict(ver).items()],
          f"- usagestats lines mentioning the package: {len(use)}", *[f"  - `{l[:160]}`" for l in use[:10]], ""]

    hashes = read_csv(case / "hashes.csv")
    bad = [h["file"] for h in hashes if not (acq / h["file"]).exists() or sha256(acq / h["file"]) != h["sha256"]]
    L += ["## Integrity", "", f"- Device-side tar SHA-256: {info['device_tar_sha256']}",
          f"- {len(hashes) - len(bad)}/{len(hashes)} acquired files match hashes.csv", *[f"  - CHANGED: {b}" for b in bad], ""]

    manifest = read_csv(case / "manifest.csv")
    if (an / "wipe_status.csv").exists():
        L += ["## Wipe outcome per test file", "", "| Test file | Status | % original blocks | Overwrite pattern |", "|---|---|---|---|"]
        L += [f"| {s['test_file']} | {s['status']} | {s['percent_original_blocks']} | {s['overwrite_pattern']} |"
              for s in read_csv(an / "wipe_status.csv")]
        res = read_csv(an / "residue.csv") if (an / "residue.csv").exists() else []
        if res:
            L += ["", f"**Wipe residue:** {len(res)} file(s) not created by the examiner remain in the test folder "
                  "(renamed leftovers of wiped files):", "", "| File | Size | Modified (UTC) | Content |", "|---|---|---|---|"]
            L += [f"| `{r['file']}` | {r['size']} | {r['mtime_utc']} | {r['content']} |" for r in res]
        hits = read_csv(an / "traces.csv")
        traced = {h["test_file"] for h in hits}
        by_type = {}
        for h in hits:
            by_type[h["evidence_type"]] = by_type.get(h["evidence_type"], 0) + int(h["count"])
        L += ["", "## Traces of wiped files", "",
              f"- Evidence completeness (test files with at least one trace): {len(traced)}/{len(manifest)}"
              f" = {100 * len(traced) / max(len(manifest), 1):.1f}%",
              *[f"- {k}: {v} hits" for k, v in sorted(by_type.items())], "",
              "| Test file | Evidence file | Type | Matched | Count |", "|---|---|---|---|---|"]
        L += [f"| {h['test_file']} | `{h['evidence_file']}` | {h['evidence_type']} | {h['matched']} ({h['encoding']}) | {h['count']} |"
              for h in hits[:200]]
        L.append("")

    events = [(r["device_mtime_iso"], f"test file written: {r['name']}") for r in manifest]
    events.append((info["acquired_utc"], "acquisition started"))
    summ = an / "queries" / "summary.json"
    if summ.exists():
        s = json.loads(summ.read_text(encoding="utf-8"))
        L += ["## Fixed vs schema-aware queries", "", comparison_table(s["totals"]), "",
              "| Query | Fixed | Schema-aware | Adaptation |", "|---|---|---|---|"]
        for r in s["results"]:
            f, ad = r["fixed"], r["adaptive"]
            L.append(f"| {r['id']} | {'OK' if f['ok'] else 'FAIL'} ({f['rows']}) | {'OK' if ad['ok'] else 'FAIL'} ({ad['rows']}) | "
                     f"{'; '.join(ad['notes']) or '-'} |")
            if ad["ok"]:
                rows = read_csv(an / "queries" / f"{r['id']}_adaptive.csv")
                for row in rows:
                    for col, v in row.items():
                        iso = epoch_to_iso(int(v)) if v.lstrip("-").isdigit() else None
                        if iso:
                            events.append((iso, f"{r['id']}.{col} " + ", ".join(f"{k}={x}" for k, x in row.items())[:200]))
        L.append("")
    L += ["## Timeline (UTC)", "", *[f"- {t}  {e}" for t, e in sorted(events)], ""]
    out = an / "report.md"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text("\n".join(L), encoding="utf-8")
    print(f"report -> {out}")


# ---------------------------------------------------------------- self-test (no device needed)
def cmd_selftest(a):
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        def mk(run, ddl, rows, deleted=None):
            d = root / "cases" / run / "acquisition" / "app" / "data" / "data" / "com.demo.wiper" / "databases"
            d.mkdir(parents=True)
            con = sqlite3.connect(d / "wipe.db")
            con.execute("PRAGMA secure_delete=OFF")
            con.executescript(ddl)
            table = re.search(r"CREATE TABLE (\w+)", ddl).group(1)
            ph = ",".join("?" * len(rows[0]))
            con.executemany(f"INSERT INTO {table} VALUES ({ph})", rows)
            if deleted:
                con.execute(f"INSERT INTO {table} VALUES ({ph})", deleted)
                con.commit()
                con.execute(f"DELETE FROM {table} WHERE id=?", (deleted[0],))
            con.commit()
            con.close()
        common = "CREATE TABLE settings (key TEXT, value TEXT); CREATE TABLE ads_cache (id INTEGER, blob BLOB);"
        mk("v1", "CREATE TABLE wipe_log (id INTEGER, path TEXT, time INTEGER, size INTEGER);" + common,
           [(1, "/sdcard/Download/DF_Test/a.jpg", 1765843200, 65536)],
           deleted=(2, "/sdcard/Download/DF_Test/secret_deleted.pdf", 1765843300, 1024))
        mk("v2", "CREATE TABLE wipe_history (id INTEGER, file_path TEXT, timestamp INTEGER, size_bytes INTEGER, algorithm TEXT);"
           "CREATE TABLE settings (key TEXT, value TEXT);",
           [(1, "/sdcard/Download/DF_Test/a.jpg", 1765843200000, 65536, "DoD 5220.22-M")])
        s1 = schema_of(root / "cases" / "v1" / "acquisition" / "app")
        s2 = schema_of(root / "cases" / "v2" / "acquisition" / "app")
        diff = diff_snapshots(s1, s2)
        d = diff["dbs"]["wipe.db"]
        assert d["tables_renamed"] == {"wipe_log": "wipe_history"}, d
        assert d["tables_removed"] == ["ads_cache"], d
        c = d["tables"]["wipe_log"]
        assert c["columns_renamed"] == {"path": "file_path", "time": "timestamp", "size": "size_bytes"}, c
        assert c["columns_added"] == ["algorithm"], c
        assert d["tables"]["settings"]["columns_renamed"] == {}, d

        queries = [{"id": "wipe.wipe_log", "db": "wipe.db", "table": "wipe_log", "columns": ["id", "path", "time", "size"]},
                   {"id": "wipe.ads_cache", "db": "wipe.db", "table": "ads_cache", "columns": ["id", "blob"]}]
        r1 = run_queries(root / "cases" / "v1" / "acquisition" / "app", queries, None, root / "out1")
        assert r1[0]["fixed"]["ok"] and r1[0]["fixed"]["rows"] == 1, r1
        r2 = run_queries(root / "cases" / "v2" / "acquisition" / "app", queries, diff, root / "out2")
        assert not r2[0]["fixed"]["ok"], r2
        assert r2[0]["adaptive"]["ok"] and r2[0]["adaptive"]["fields"] == 5, r2
        assert r2[1]["adaptive"]["error"] == "unmappable", r2
        t = totals(r2)
        assert t["fixed"]["success_rate"] == 0 and t["adaptive"]["success_rate"] == 50, t

        # deleted SQLite row: invisible to SELECT, still found by the raw byte search
        db1 = root / "cases" / "v1" / "acquisition" / "app" / "data" / "data" / "com.demo.wiper" / "databases" / "wipe.db"
        assert b"secret_deleted.pdf" in db1.read_bytes()
        con = sqlite3.connect(db1)
        assert all("secret_deleted" not in str(r) for r in con.execute("SELECT * FROM wipe_log"))
        con.close()

        assert epoch_to_iso(1765843200000) == epoch_to_iso(1765843200)
        assert make_body("jpg", "M-", 8192)[:2] == b"\xff\xd8" and make_body("txt", "M-", 100)[:2] == b"M-"
        assert overwrite_pattern(b"\x00" * 10) == "constant 0x00"
    print("selftest OK")
    print("sample diff:\n  " + "\n  ".join(diff_lines(diff)))
    print(comparison_table(t))


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--root", default=".", help="project folder (default: current)")
    p.add_argument("--serial", default=os.environ.get("ANDROID_SERIAL", "127.0.0.1:16384"), help="adb device serial")
    sub = p.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("testfiles"); s.add_argument("run")
    s.add_argument("--dir", default=DEVICE_DIR, help=f"device folder for the test files (default {DEVICE_DIR})")
    s.add_argument("--real", action="store_true", help="also push 1 real camera JPEG and 1 real PDF (one marker each)")
    s = sub.add_parser("acquire"); s.add_argument("run"); s.add_argument("package")
    s.add_argument("--full", action="store_true", help="also acquire /data/data and /data/user_de/0 of every app")
    s.add_argument("--sdcard", nargs="+", default=["."], help="paths under /storage/emulated/0 to acquire (default: all)")
    s = sub.add_parser("rawscan"); s.add_argument("run"); s.add_argument("--label", required=True)
    s.add_argument("--full", action="store_true", help="also stream the whole filesystem through strings|grep (~13 min)")
    for name in ("traces", "sources", "schema", "genqueries", "report"):
        sub.add_parser(name).add_argument("run")
    s = sub.add_parser("diff"); s.add_argument("old"); s.add_argument("new")
    s.add_argument("--threshold", type=float, default=RENAME_THRESHOLD, help="rename-matching threshold (default 0.6)")
    s = sub.add_parser("query"); s.add_argument("run"); s.add_argument("--queries", required=True); s.add_argument("--diff")
    sub.add_parser("selftest")
    a = p.parse_args()
    globals()[f"cmd_{a.cmd}"](a)


if __name__ == "__main__":
    main()
