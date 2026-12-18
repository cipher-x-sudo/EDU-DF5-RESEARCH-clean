"""Static analysis of the six file-wiper APKs (androguard 4.x, pure Python; APKs are parsed as data only).

Usage:  python -I E:/DF/static/run_static.py
Writes: E:/DF/static/static_analysis.json and E:/DF/static/decompiled/<apk>/*.txt (evidence methods).
"""
import hashlib, json, re, sys
from pathlib import Path

sys.path.insert(0, "E:/DF/work/pylib_ag")
from androguard.misc import AnalyzeAPK  # noqa: E402
from androguard.decompiler.decompile import DvMethod  # noqa: E402
from loguru import logger  # noqa: E402

logger.remove()

APKS = Path("E:/DF/apks")
OUT = Path("E:/DF/static")
SOURCES = {
    "shredder": "github.com/viruchith/AndroidShredder",
    "ashes": "github.com/norypt-website/Ashes",
    "extirpater": "F-Droid (Divested Computing)",
}
FILES = ["shredder_v1.0", "shredder_v1.6.1", "ashes_v1.0.0", "ashes_v1.1.0", "extirpater_v1.6", "extirpater_v1.8"]

# (category, class, method regex) -- callers of these are reported with full signatures.
APIS = [
    ("overwrite", "Ljava/io/RandomAccessFile;", "^(<init>|write|seek|setLength|getFD|getChannel|length)$"),
    ("overwrite", "Ljava/io/FileOutputStream;", "^(<init>|write|getFD|getChannel|flush)$"),
    ("overwrite", "Ljava/nio/channels/FileChannel;", "^(write|force|truncate|position|size)$"),
    ("overwrite", "Ljava/io/OutputStream;", "^(write|flush)$"),
    ("overwrite", "Landroid/content/ContentResolver;", "^(openOutputStream|openFileDescriptor)$"),
    ("random", "Ljava/security/SecureRandom;", "^(<init>|nextBytes|getInstanceStrong|getInstance)$"),
    ("random", "Ljava/util/Random;", "^(<init>|nextBytes|nextInt|nextLong)$"),
    ("random", "Lkotlin/random/Random;", ".*"),
    ("random", "Ljava/util/UUID;", "^randomUUID$"),
    ("fill", "Ljava/util/Arrays;", "^fill$"),
    ("sync", "Ljava/io/FileDescriptor;", "^sync$"),
    ("sync", "Landroid/system/Os;", "^(fsync|fdatasync|ftruncate)$"),
    ("overwrite", "Landroid/system/Os;", "^(open|pwrite|write|posix_fallocate|statvfs|mkdir)$"),
    ("delete", "Landroid/system/Os;", "^(unlink|remove|rename|rmdir)$"),
    ("overwrite", "Ljava/nio/channels/FileChannel;", "^open$"),
    ("overwrite", "Ljava/nio/file/Files;", "^(newByteChannel|newOutputStream|write)$"),
    ("delete", "Ljava/io/File;", "^(delete|deleteOnExit|renameTo|getFreeSpace|getUsableSpace|createTempFile|listFiles|createNewFile)$"),
    ("delete", "Landroid/provider/DocumentsContract;", "^(deleteDocument|renameDocument|buildDocumentUriUsingTree|getTreeDocumentId|createDocument)$"),
    ("delete", "Landroid/content/ContentResolver;", "^(delete|takePersistableUriPermission)$"),
    ("delete", "Landroidx/documentfile/provider/DocumentFile;", "^(delete|renameTo|fromTreeUri|fromSingleUri)$"),
    ("delete", "Ljava/nio/file/Files;", "^(delete|deleteIfExists|move)$"),
    ("mediastore", "Landroid/provider/MediaStore;", ".*"),
    ("mediastore", "Landroid/provider/MediaStore$Files;", ".*"),
    ("mediastore", "Landroid/media/MediaScannerConnection;", "^scanFile$"),
    ("storage", "Landroid/os/Environment;", "^(getExternalStorageDirectory|isExternalStorageManager|getExternalStoragePublicDirectory|getDataDirectory)$"),
    ("storage", "Landroid/content/Context;", "^(getCacheDir|getExternalCacheDir|getExternalCacheDirs|getFilesDir|getExternalFilesDir|getExternalFilesDirs|getDatabasePath|getSharedPreferences|deleteDatabase|getDir|openFileOutput)$"),
    ("storage", "Landroid/os/StatFs;", ".*"),
    ("persistence", "Landroid/database/sqlite/SQLiteOpenHelper;", "^(<init>|getWritableDatabase|getReadableDatabase)$"),
    ("persistence", "Landroid/database/sqlite/SQLiteDatabase;", "^(execSQL|insert|openOrCreateDatabase|rawQuery)$"),
    ("persistence", "Landroid/content/SharedPreferences$Editor;", "^put"),
    ("persistence", "Landroid/content/SharedPreferences;", "^get"),
    ("persistence", "Landroidx/preference/PreferenceManager;", "^getDefaultSharedPreferences$"),
    ("persistence", "Landroid/preference/PreferenceManager;", "^getDefaultSharedPreferences$"),
    ("persistence", "Landroid/util/Log;", "^[dewiv]$"),
]
LIB_PREFIXES = ("Landroidx/", "Landroid/support/", "Lkotlin/", "Lkotlinx/", "Lcom/google/", "Lorg/intellij/", "Lorg/jetbrains/", "Lokio/", "Lokhttp3/", "Lj$/", "Lorg/uncommons/")
WIPE_RE = re.compile(r"\b(DoD|Gutmann|NIST|Schneier|VSITR|RCMP|Peter|DSE|HMG|zero(?:s|es)?|random|pass(?:es)?|1-?pass|3-?pass|7-?pass|35-?pass|overwrit\w*|shred\w*|wipe\w*|secure(?:ly)? delet\w*|erase\w*|free space|fill\w*)\b", re.I)
ARTIFACT_RE = re.compile(r"(\.shred|\.tmp$|\.bin$|\.nomedia|journal|_Temp|wipe_|\.ashes|ashes-|shredder_|crumb|fill-|^n-$|^names$|%0\d+d)")
PERSIST_RE = re.compile(r"(CREATE TABLE|room_master_table|INSERT INTO|\.db\b|\.log\b|history|_prefs|shared_prefs|datastore|preferences_pb)", re.I)


def sha256(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def expected_sums():
    out = {}
    for line in (APKS / "SHA256SUMS.txt").read_text().splitlines():
        if line.strip():
            h, name = line.split(None, 1)
            out[name.lstrip("*").strip()] = h.lower()
    return out


def is_lib(cls):
    return cls.startswith(LIB_PREFIXES)


def app_ns(pkg):
    return "L" + pkg.replace(".", "/") + "/"


def method_strings(m):
    """const-string values inside an encoded method (EncodedMethod)."""
    out = []
    if m.get_code() is None:
        return out
    for ins in m.get_instructions():
        if ins.get_name().startswith("const-string"):
            out.append(ins.get_output().split(", ", 1)[1].strip('"'))
    return out


def decompile(ma):
    m = ma.get_method()
    try:
        dv = DvMethod(ma)
        dv.process(doAST=False)
        return dv.get_source()
    except Exception as e:  # decompiler failure is non-fatal; fall back to smali
        return f"// decompile failed: {e}\n" + "\n".join(f"{i.get_name()} {i.get_output()}" for i in m.get_instructions())


def api_callers(dx):
    hits = {}
    for cat, cls, mre in APIS:
        for ma in dx.find_methods(classname=re.escape(cls) + "$", methodname=mre):
            api = f"{cls[1:-1].replace('/', '.')}.{ma.name}{ma.descriptor}"
            for _, caller, _ in ma.get_xref_from():
                csig = f"{caller.class_name}->{caller.name}{caller.descriptor}"
                hits.setdefault((cat, api), set()).add(csig)
    return hits


def manifest_info(a):
    xml = a.get_android_manifest_xml()
    ns = "{http://schemas.android.com/apk/res/android}"
    app = xml.find("application")
    attrs = {k.replace(ns, "android:"): v for k, v in (app.attrib.items() if app is not None else [])}
    comps = []
    for tag in ("activity", "activity-alias", "service", "receiver", "provider"):
        for el in xml.iter(tag):
            comps.append({"type": tag, "name": el.get(ns + "name"),
                          "exported": el.get(ns + "exported"),
                          "foregroundServiceType": el.get(ns + "foregroundServiceType"),
                          "actions": [x.get(ns + "name") for x in el.iter("action")]})
    return attrs, comps


def analyse(stem, exp):
    path = APKS / f"{stem}.apk"
    h = sha256(path)
    a, ds, dx = AnalyzeAPK(str(path))
    pkg = a.get_package()
    certs = a.get_certificates()
    app_attrs, comps = manifest_info(a)

    # all DEX strings
    dex_strings = set()
    for d in ds:
        dex_strings.update(d.get_strings())
    # resource strings (default locale)
    res_strings = {}
    try:
        arsc = a.get_android_resources()
        for p in arsc.get_packages_names():
            for locale in arsc.get_locales(p):
                if locale != "\x00\x00":
                    continue
                for k, v in arsc.values[p][locale].get("string", []):
                    res_strings[k] = v
    except Exception as e:
        res_strings["__error__"] = str(e)

    hits = api_callers(dx)
    ns = app_ns(pkg)
    api_usage = {}
    for (cat, api), callers in sorted(hits.items()):
        nonlib = sorted(c for c in callers if not is_lib(c))
        if nonlib:
            api_usage.setdefault(cat, {})[api] = nonlib

    # Candidate wipe methods: non-library methods that call a write API AND a delete/random API.
    def callers_of(cat_filter, api_filter):
        s = set()
        for (cat, api), callers in hits.items():
            if cat in cat_filter and re.search(api_filter, api):
                s |= {c for c in callers if not is_lib(c)}
        return s
    writers = callers_of({"overwrite"}, r"(RandomAccessFile\.write|FileOutputStream\.write|FileChannel\.write|OutputStream\.write)")
    randoms = callers_of({"random", "fill"}, r".")
    deleters = callers_of({"delete"}, r"(\.delete|deleteDocument|deleteIfExists|renameTo|renameDocument)")
    wipe_cands = sorted(writers & (randoms | deleters)) or sorted(writers)

    # Evidence: decompile wipe candidates + any method in the app namespace that touches write/delete/sync/random
    ev_dir = OUT / "decompiled" / stem
    ev_dir.mkdir(parents=True, exist_ok=True)
    to_dump = set(wipe_cands) | writers | deleters | randoms | callers_of({"sync", "storage", "persistence", "mediastore"}, r".")
    dumped, mstrings = [], {}
    for ma in dx.get_methods():
        if ma.is_external():
            continue
        sig = f"{ma.class_name}->{ma.name}{ma.descriptor}"
        if sig in to_dump or ma.class_name.startswith(ns):  # also dump every method of the un-obfuscated app namespace
            m = ma.get_method()
            mstrings[sig] = method_strings(m)
            fn = re.sub(r"[^A-Za-z0-9_.$-]", "_", sig)[:150] + ".txt"
            (ev_dir / fn).write_text(f"// {sig}\n" + decompile(ma), encoding="utf-8")
            dumped.append(sig)

    # persistence indicators
    room_subclasses = sorted(c.name for c in dx.get_classes()
                             if not c.is_external() and c.get_vm_class().get_superclassname() in ("Landroidx/room/RoomDatabase;",))
    sqlite_helpers = sorted(c.name for c in dx.get_classes()
                            if not c.is_external() and c.get_vm_class().get_superclassname() == "Landroid/database/sqlite/SQLiteOpenHelper;")
    pref_methods = {s: v for s, v in mstrings.items()
                    if any("SharedPreferences" in api for (cat, api), cs in hits.items() if s in cs)}
    persistence = {
        "room_present": any(s.startswith("Landroidx/room/") for s in (c.name for c in dx.get_classes())) or "room_master_table" in " ".join(dex_strings),
        "room_database_subclasses": room_subclasses,
        "sqliteopenhelper_subclasses": sqlite_helpers,
        "create_table_strings": sorted(s for s in dex_strings if "CREATE TABLE" in s.upper())[:60],
        "db_filename_strings": sorted(s for s in dex_strings if re.fullmatch(r"[\w.-]+\.db", s)),
        "workmanager_classes_present": any(c.name.startswith("Landroidx/work/") for c in dx.get_classes() if not c.is_external()),
        "workmanager_manifest_components": [c["name"] for c in comps if c["name"] and c["name"].startswith("androidx.work")],
        "workmanager_strings": sorted(s for s in dex_strings if s.startswith("androidx.work") or s in ("WorkManager", "androidx.work.workdb"))[:30],
        "datastore_present": any(c.name.startswith("Landroidx/datastore/") for c in dx.get_classes() if not c.is_external())
                             or any("preferences_pb" in s or ".preferences_pb" in s for s in dex_strings),
        "datastore_strings": sorted(s for s in dex_strings if "preferences_pb" in s or "datastore" in s.lower())[:20],
        "sharedprefs_methods_with_const_strings": pref_methods,
        "other_persistence_strings": sorted(s for s in dex_strings if PERSIST_RE.search(s) and len(s) < 200)[:80],
    }

    storage = {
        "MANAGE_EXTERNAL_STORAGE": "android.permission.MANAGE_EXTERNAL_STORAGE" in a.get_permissions(),
        "READ_EXTERNAL_STORAGE": "android.permission.READ_EXTERNAL_STORAGE" in a.get_permissions(),
        "WRITE_EXTERNAL_STORAGE": "android.permission.WRITE_EXTERNAL_STORAGE" in a.get_permissions(),
        "requestLegacyExternalStorage": app_attrs.get("android:requestLegacyExternalStorage"),
        "preserveLegacyExternalStorage": app_attrs.get("android:preserveLegacyExternalStorage"),
        "saf_intent_strings": sorted(s for s in dex_strings if re.search(r"(OPEN_DOCUMENT|CREATE_DOCUMENT|GET_CONTENT|MANAGE_APP_ALL_FILES|MANAGE_ALL_FILES)", s)),
        "permission_strings_in_dex": sorted(s for s in dex_strings if s.startswith("android.permission.")),
    }

    return {
        "file": path.name,
        "source": SOURCES[stem.split("_")[0]],
        "sha256": h,
        "sha256_expected": exp.get(path.name),
        "sha256_match": exp.get(path.name) == h,
        "size_bytes": path.stat().st_size,
        "package": pkg,
        "versionName": a.get_androidversion_name(),
        "versionCode": a.get_androidversion_code(),
        "minSdk": a.get_min_sdk_version(),
        "targetSdk": a.get_target_sdk_version(),
        "signature_schemes": {"v1": a.is_signed_v1(), "v2": a.is_signed_v2(), "v3": a.is_signed_v3()},
        "signers": [{"sha256": c.sha256_fingerprint.replace(" ", "").lower(),
                     "subject": c.subject.human_friendly, "issuer": c.issuer.human_friendly,
                     "serial": str(c.serial_number), "not_before": str(c.not_valid_before),
                     "not_after": str(c.not_valid_after)} for c in certs],
        "permissions": sorted(a.get_permissions()),
        "application_attrs": app_attrs,
        "components": comps,
        "dex_count": len(ds),
        "obfuscated": sum(1 for c in dx.get_classes() if not c.is_external() and re.fullmatch(r"L[a-z0-9]{1,3}(/[a-z0-9]{1,3})?;", c.name)),
        "app_namespace_classes": sorted(c.name for c in dx.get_classes() if not c.is_external() and c.name.startswith(ns)),
        "api_usage_nonlibrary_callers": api_usage,
        "wipe_candidate_methods": wipe_cands,
        "const_strings_in_evidence_methods": mstrings,
        "decompiled_evidence_dir": str(ev_dir),
        "storage": storage,
        "persistence": persistence,
        "artifact_name_strings": sorted(s for s in dex_strings if len(s) < 60 and ARTIFACT_RE.search(s)),
        "static_field_init_values_app_ns": {f"{c.get_name()}->{fl.get_name()}": fl.get_init_value().get_value()
                                            for d in ds for c in d.get_classes() if c.get_name().startswith(ns)
                                            for fl in c.get_fields() if fl.get_init_value() is not None},
        "native_libs": sorted(n for n in a.get_files() if n.endswith(".so")),
        "wipe_strings_resources": {k: v for k, v in sorted(res_strings.items()) if WIPE_RE.search(str(v)) or WIPE_RE.search(k)},
        "wipe_strings_dex": sorted(s for s in dex_strings if WIPE_RE.search(s) and len(s) < 160 and not s.startswith(("L", "(", "[")) and " " in s)[:400],
        "device_admin_policies": device_admin_policies(a),
    }


def device_admin_policies(a):
    from androguard.core.axml import AXMLPrinter
    out = {}
    for n in a.get_files():
        if n.startswith("res/") and n.endswith(".xml"):
            try:
                x = AXMLPrinter(a.get_file(n)).get_xml_obj()
            except Exception:
                continue
            if x is not None and x.tag == "device-admin":
                out[n] = [p.tag for up in x.iter("uses-policies") for p in up]
    return out


def version_diff(old, new):
    keyset = lambda r: {"permissions": set(r["permissions"]),
                        "components": {c["name"] for c in r["components"]},
                        "app_namespace_classes": set(r["app_namespace_classes"]),
                        "artifact_name_strings": set(r["artifact_name_strings"]),
                        "native_libs": set(r["native_libs"])}
    o, n = keyset(old), keyset(new)
    d = {k: {"added": sorted(n[k] - o[k]), "removed": sorted(o[k] - n[k])} for k in o}
    d["signer_changed"] = [s["sha256"] for s in old["signers"]] != [s["sha256"] for s in new["signers"]]
    d["signers"] = {"old": [s["sha256"] for s in old["signers"]], "new": [s["sha256"] for s in new["signers"]]}
    for k in ("versionName", "versionCode", "minSdk", "targetSdk", "signature_schemes", "application_attrs", "device_admin_policies"):
        if old[k] != new[k]:
            d[k] = {"old": old[k], "new": new[k]}
    for k in ("room_present", "workmanager_classes_present", "datastore_present"):
        if old["persistence"][k] != new["persistence"][k]:
            d["persistence." + k] = {"old": old["persistence"][k], "new": new["persistence"][k]}
    sp = lambda r: {s for v in r["persistence"]["sharedprefs_methods_with_const_strings"].values() for s in v}
    d["sharedprefs_related_const_strings"] = {"added": sorted(sp(new) - sp(old)), "removed": sorted(sp(old) - sp(new))}
    return d


# Analyst findings: read manually from decompiled/<apk>/ and find_str.py output; each cites where it was seen.
# Obfuscated (R8) names are per-build; they are only valid for the APK they are listed under.
FINDINGS = {
    "shredder_v1.0": {
        "file_shred": {
            "method": "Lkc1;->f(Ljava/io/File;)V (per file; recurses into directories, then File.delete on the dir)",
            "passes": "3 fixed passes: [1] SecureRandom (Lkc1;->a static SecureRandom, nextBytes), [2] repeating 0xAA 0x55, [3] SecureRandom. Log strings '[Pass 1/3]'..'[Pass 3/3]'. No algorithm choice in this build.",
            "write_api": "java.io.RandomAccessFile(file,'rw'); Lkc1;->e(RandomAccessFile; J [B)V seeks to 0 and writes 1 MiB (1048576) chunks up to the original length",
            "sync": "RandomAccessFile.getFD().sync() after every pass",
            "rename": "File.renameTo(<same dir>/<16 random chars a-zA-Z0-9>) (kotlin.random)",
            "truncate": "RandomAccessFile.setLength(0) on the renamed file",
            "delete": "File.delete(), fallback File.deleteOnExit(); on overwrite error the original is still deleted",
        },
        "free_space_and_device_wipe": "ShredderService.onStartCommand: Intent extra 'fullWipe'=true runs Lo2;->run() case 11: writes ONE file <Environment.getExternalStorageDirectory()>/wipe_free_space_<currentTimeMillis>.tmp with 1 MiB SecureRandom chunks until IOException (disk full), no fsync, File.delete(), then DevicePolicyManager.wipeData(0) (factory reset). Device-admin XML res/sW.xml declares <wipe-data/>. UI string 'Authenticate to wipe entire storage and reset device.'",
        "logging": "Lkc1;->a(String) appends to an in-memory Compose state list capped at 200 entries; no file/DB write seen",
        "persistence": "No SQLite/Room/WorkManager/DataStore; no getSharedPreferences caller in app code found",
    },
    "shredder_v1.6.1": {
        "file_shred": {
            "method": "Lgk1;->v(Ljava/io/File; Lck1; Z)V (File path); SAF variant Lgk1;->w(Landroid/content/Context; Len1; Lck1; Z)V",
            "passes": "Pass list from the selected algorithm (Lck1 .c). Algorithms defined in static initialisers: Lyj1; 'Fast (1-pass)' = 1x random; Lbk1; 'Standard (3-pass)' = random, 0xAA/0x55, random (default: Lgk1;-><clinit> sets gk1.l/gk1.t = bk1.f); Lxj1; 'DoD 5220.22-M (7-pass)' = 0x00, 0xFF, random, 0x96, 0x00, 0xFF, random; Lak1; 'Schneier (7-pass)' = 0x00, 0xFF, 5x random; Lzj1; 'Gutmann (35-pass)' = 4x random, 27 fixed patterns, 4x random",
            "pattern_fill": "Lgk1;->i([B I Ldk1; J)V: random -> SecureRandom.nextBytes (Lgk1;->a); zeros -> Arrays.fill(buf,0); ones -> Arrays.fill(buf,-1); pattern -> repeating byte[]",
            "write_api": "RandomAccessFile(file,'rw').seek(0) + write(buf,0,n) in 1 MiB chunks; SAF: ContentResolver.openFileDescriptor(uri,'rw'/'w'/'wt')",
            "sync": "RandomAccessFile.getFD().sync() after each pass; SAF: ParcelFileDescriptor.getFileDescriptor().sync()",
            "rename": "File.renameTo(16 random chars, Lgk1;->p() using SecureRandom); SAF: DocumentsContract.renameDocument(…, gk1.p())",
            "truncate": "RandomAccessFile.setLength(0)",
            "delete": "File.delete()/deleteOnExit(); SAF: DocumentsContract.deleteDocument. Deletion is optional: 'Shred in place' vs 'Shred & Delete' controlled by pref delete_after_shred (third arg Z of gk1.v)",
        },
        "free_space_wipe": "ShredderService.onStartCommand -> Lek1;->run(): directory = targetDirPath extra (e.g. <volume>/.shredder_wipe_cache) or getExternalCacheDir() (fallback <ext>/Android/data/<pkg>/cache) + /<sessionId>/; files 'wipe_<n>.bin' written with RandomAccessFile in 1 MiB chunks using the FIRST pass of the selected algorithm (qo.Y = firstOrNull, default random), getFD().sync(); StatFs.getAvailableBytes for estimate. SAF variant creates dir '.shredder_wipe_<id>' via DocumentsContract.createDocument and files via createDocument, then deleteDocument. Cleanup Lgk1;->e(File) -> Lgk1;->u(File): rename to random name, setLength(0), sync, delete; session dir deleted.",
        "nuclear_wipe": "Still present: Lq2;->run() case 11 writes <ExternalStorageDirectory>/wipe_free_space_<ms>.tmp, cleans via gk1.u, then DevicePolicyManager.wipeData(0). UI strings 'NUCLEAR WIPE', 'Wipe & Reset', 'Permanently wipe all storage and factory reset the device. This is IRREVERSIBLE.'",
        "logging": "Lgk1;->a/b(String) append to in-memory state lists capped at 200 entries; Log.w('ShredderService', …) only for WakeLock errors",
        "persistence": "SharedPreferences 'shredder_prefs' (Lhk1;-><init>(Context)) keys: selected_algorithm (Lgk1;->x), delete_after_shred (Lgk1;->z), allow_high_risk_override (Lgk1;->y). DEX string 'shredder_auth_gate_key' (not determined what store it names). No SQLite/Room/WorkManager/DataStore.",
    },
    "ashes_v1.0.0": {
        "free_space_wipe_engine": {
            "class": "Ls4/f; (constructor Ls4/f;-><init>(La5/c; Lu4/h; Ls4/g; Ld5/d;)V)",
            "workspace": "'.ashes-ws-<jobId>' directory (Os.mkdir 0700, Ls4/f;->j()V) under a per-volume root built in La/a;->s(AshesApp): getFilesDir()/ashes (internal) and getExternalFilesDirs(null)[i]/ashes for i>0 (secondary/removable volumes only). Contains '.nomedia' and 'journal.bin' (CRC32-protected 32-byte progress records, Ls4/f;->f; preallocated with Os.posix_fallocate in Ll4/f;->s).",
            "fill_files": "'fill-%06d.shred' (Ls4/f;->e): size per file = statvfs f_bavail*f_frsize / 64 clamped to [64 MiB, 1 GiB]; written until <64 bytes left",
            "crumb_files": "'crumb-%06d.shred' (Ls4/f;->b) — small files of descending tier sizes to fill partial blocks (UI: 'Small files fill the partial blocks the large files could not reach.')",
            "name_scrub": "Ls4/f;->h(): creates N empty files 'n-<random [A-Za-z0-9_-]>' in '<workspace>/names' (Os.open O_CREAT|O_EXCL), fsyncs dir, then deletes them (directory-entry / file-table scrub)",
            "header": "each fill/crumb file starts with a 64-byte header (Lx4/b; job id, index, kind, pass, time); verify pass Ls4/f;->n() reads it back",
            "write_api": "Os.open (La5/c;->b O_RDWR|O_CREAT|O_EXCL|O_NOFOLLOW) + Os.pwrite (La5/d;->b(J Ljava/nio/ByteBuffer;)I), Os.fsync (La5/d;->a()) after each file; directory fsync La5/c;->k(Path)",
            "patterns": "q4/c = fixed byte pattern, q4/d = random; random stream regenerated from a 32-byte SecureRandom job key (Lb0/u0;) via Ll1/c;->q, so verification needs no stored copy. Methods named in UI strings: 'NIST SP 800-88 Rev. 1, Clear (2014)', 'Single pass, zeros', 'Single pass, random, verified', 'DoD 5220.22-M (E), 3-pass', 'DoD 5220.22-M (ECE), 7-pass', 'HMG Infosec Standard 5, Baseline/Enhanced', 'German BSI VSITR', 'Canadian RCMP TSSIT OPS-II', 'Bruce Schneier, 7-pass', 'Peter Gutmann, 35-pass'",
            "cleanup": "Ls4/f;->l(Lu4/b;)V deletes workspace via guard Ll4/i;->c(Path) -> Os.remove (ownership-checked); interrupted workspaces cleaned on BOOT_COMPLETED/MY_PACKAGE_REPLACED",
        },
        "file_shred_saf": "Ly4/c;->e(Lb5/c; I I)Ly4/f;: ContentResolver.openFileDescriptor(uri,'rw') (Lb5/c;->a), pwrite passes + fsync per pass, Os.ftruncate(fd,0), DocumentsContract.renameDocument twice to random names (Lb5/c;->b(String)), DocumentsContract.deleteDocument. Files are picked with ACTION_OPEN_DOCUMENT; takePersistableUriPermission in Le5/a;->n",
        "probe_file": "Le5/a;->n writes a 64-byte '.probe-<UUID>' with FileOutputStream in the workspace root and deletes it (writability check)",
        "persistence": "WorkManager present (androidx.work components in manifest; Lcom/norypt/ashes/boot/RecoveryWorker; enqueued by BootCleanupReceiver). Room present only as WorkManager's internal DB (CREATE TABLE WorkSpec/WorkTag/WorkName/SystemIdInfo/WorkProgress/Preference/Dependency, room_master_table; DB name string 'androidx.work.workdb'); no app-defined Room entities found. SharedPreferences only via WorkManager (Ld4/f;->a, 'androidx.work.util.preferences'). No DataStore. Logs: Log.i('Ashes','boot recovery: …').",
    },
    "ashes_v1.1.0": {
        "free_space_wipe_engine": "Same design as 1.0.0 (same strings '.ashes-ws-', 'journal.bin', 'fill-%06d.shred', 'crumb-%06d.shred', 'names', 'n-', '.nomedia'); classes renamed: engine Lg20;, file I/O La21; (Os.open/fsync/mkdir/remove), positional writer Lyq0; (Os.pwrite Lyq0;->c, Os.fsync Lyq0;->a, Os.ftruncate Lyq0;->d), journal preallocation Lmo;->o (posix_fallocate), volumes Lbf1;->j(AshesApp)",
        "new_native_io": "Lcom/norypt/ashes/platform/fs/NativeIo; with native fadviseDontNeed(I)I in lib/*/libashes_io.so, called from NativeIo.a(FileDescriptor) — posix_fadvise(DONTNEED) to drop page cache (inferred from name; native code not disassembled)",
        "file_shred_saf": "Lbe;->d(Lct; I I)Lm91;: openFileDescriptor + DocumentsContract.deleteDocument (same flow as 1.0.0)",
        "persistence": "WorkManager and Room removed (no androidx.work components, no CREATE TABLE strings); BootCleanupReceiver now runs cleanup in a coroutine with goAsync() instead of a Worker. No SharedPreferences/SQLite/DataStore in app code found.",
    },
    "extirpater_v1.6": {
        "free_space_wipe": "see extirpater_v1.8 (decompiled code identical except About text 'Version: 1.6-33 License: GPLv3')",
    },
    "extirpater_v1.8": {
        "drives": "MainActivity.onCreate: Drive(getCacheDir(), substandard=false) [internal /data/data/<pkg>/cache] and, if external storage mounted and SDK>=19, Drive(getExternalCacheDirs()[1 if >1 else 0], substandard=true)",
        "file_table_fill": "Drive$Eraser.doInBackground: if MainActivity.fillFileTable (static default true), creates 20000 (internal) / 2000 (external) EMPTY files '<dir>/Extirpater_Temp-<16 chars a-zA-Z0-9 from CMWC4096RNG>' via File.createNewFile(), then deletes them with Utils.deleteFilesByPrefix(dir,'/Extirpater_Temp-')",
        "free_space_fill": "Then creates spaceFreeOrig/20000000 files '<dir>/Extirpater_Temp-<16 chars from SecureRandom>', each written once with FileOutputStream.write(byte[20000000]) (20 MB) while getFreeSpace() >= 20 MB; flush()+close(); NO fsync/FileDescriptor.sync; stops on IOException",
        "data": "Drive.getDataArray(I I)[B by MainActivity.dataOutput (static default 1 = java.util.Random): 0 'zeroes' = Utils.generateByteArray(255, 20000000) i.e. 0xFF bytes despite the label; 1 java.util.Random; 2 XORShiftRNG; 3 MersenneTwisterRNG; 4 CMWC4096RNG (org.uncommons.maths); 5 SecureRandom. Single pass only.",
        "cleanup": "Drive$Eraser.onPostExecute and Drive.<init> call Utils.deleteFilesByPrefix -> File.delete() on every file whose path contains '/Extirpater_Temp-'",
        "logging": "android.util.Log.d('Extirpater', …) only (logcat); no files/prefs/DB",
        "permissions": "none requested; uses only app-private cache dirs",
    },
}


def main():
    exp = expected_sums()
    results = []
    for stem in FILES:
        print("analysing", stem, flush=True)
        results.append(analyse(stem, exp))
    assert all(r["sha256_match"] for r in results), "SHA-256 mismatch vs SHA256SUMS.txt"
    for r in results:
        r["analyst_findings"] = FINDINGS.get(r["file"].removesuffix(".apk"), {})
    for i in range(0, len(results), 2):  # FILES is ordered (old, new) per app
        results[i + 1]["diff_vs_previous_version"] = version_diff(results[i], results[i + 1])
    (OUT / "static_analysis.json").write_text(json.dumps(results, indent=2, default=str), encoding="utf-8")
    print("wrote", OUT / "static_analysis.json")


if __name__ == "__main__":
    main()
