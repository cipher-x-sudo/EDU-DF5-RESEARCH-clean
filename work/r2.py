"""R2 experiment runner: one run = push -> raw check -> action -> raw check -> acquire -> traces -> sources.

python work/r2.py RUN ACTION PACKAGE [--full-pre] [--full-post]
ACTION: none (control A) | rm (control B) | fm (control C) | benign (control D) | shredder | ashes | extirpater
Every examiner step is appended with a UTC time to cases/RUN/runlog.txt (chain of custody).
"""
import datetime as dt, os, re, subprocess, sys, time

S = os.environ.get("ANDROID_SERIAL", "127.0.0.1:16384")
DIR = "/sdcard/Documents/DF_Test"
SDCARD = ["Documents/DF_Test", "Documents/.thumbnails", "DCIM/.thumbnails", "Android/.thumbnails"]
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "work"))
import ui  # noqa: E402

def sh(cmd):
    return subprocess.run(["adb", "-s", S, "shell", cmd], capture_output=True, text=True, encoding="utf-8", errors="replace").stdout

def log(run, msg):
    line = f"{dt.datetime.now(dt.timezone.utc).isoformat()}  {msg}"
    print(line, flush=True)
    with open(os.path.join(ROOT, "cases", run, "runlog.txt"), "a", encoding="utf-8") as f:
        f.write(line + "\n")

def dfx(*args):
    r = subprocess.run([sys.executable, "dfx.py", *args], cwd=ROOT, capture_output=True, text=True, encoding="utf-8", errors="replace")
    if r.returncode:
        sys.exit(f"dfx {' '.join(args)} failed:\n{r.stdout}\n{r.stderr}")
    return r.stdout.strip()

def left():
    return [x for x in sh(f"ls {DIR}").split() if x]

# ------------------------------------------------------------- wipe actions (UI driven)
def act_rm(run, pkg):
    sh(f"rm -f {DIR}/*")
    log(run, f"examiner: plain delete `rm -f {DIR}/*` (FUSE path, as a file manager would)")

def act_none(run, pkg):
    time.sleep(30)
    log(run, "examiner: no action, waited 30 s")

def launch(pkg):
    sh(f"am force-stop {pkg}")
    act = sh(f"cmd package resolve-activity --brief {pkg}").strip().splitlines()[-1]
    sh(f"am start -n {act}")
    time.sleep(4)

def act_shredder(run, pkg):
    ver = re.search(r"versionName=(\S+)", sh(f"dumpsys package {pkg}")).group(1)
    sh(f"appops set {pkg} MANAGE_EXTERNAL_STORAGE allow")
    sh(f"pm grant {pkg} android.permission.POST_NOTIFICATIONS")
    launch(pkg)
    if ver != "1.0":  # 1.6.1 asks for the device credential at launch
        pin = open(os.path.join(ROOT, "work", "test_pin.txt")).read().split()[-1]
        sh(f"input text {pin}"); sh("input keyevent ENTER"); time.sleep(3)
    names = [n[0] for n in ui.nodes()]
    if "Documents" not in names:
        sh("input swipe 450 1300 450 700 300"); time.sleep(1)
    ui.tap("Documents"); ui.tap("DF_Test")
    n = len(left())
    ui.tap(SHREDDER_SELECT_ALL[ver]) if isinstance(SHREDDER_SELECT_ALL[ver], str) else (
        sh("input tap %d %d" % SHREDDER_SELECT_ALL[ver]), time.sleep(1.5))
    ui.tap("Shred"); time.sleep(1.5); ui.tap("SHRED")
    log(run, f"examiner: Shredder {ver} UI: Documents > DF_Test > select all ({n} files) > Shred > SHRED (default method)")
    time.sleep(15)

SHREDDER_SELECT_ALL = {"1.0": (836, 432), "1.6.1": (836, 536)}

def tap_title(label):
    """Tap a list entry (id 'title'), not the same-named filter chip of the picker."""
    b = next(b for t, d, i, b, c in ui.nodes() if t == label and i == "title")
    sh("input tap %d %d" % ((b[0] + b[2]) // 2, (b[1] + b[3]) // 2)); time.sleep(2)

FM = "org.fossify.filemanager"
BENIGN = "org.fossify.clock"

def fm_item(name):
    for _ in range(6):
        b = next((b for t, d, i, b, c in ui.nodes() if t == name and i == "item_name"), None)
        if b:
            sh("input tap %d %d" % ((b[0] + b[2]) // 2, (b[1] + b[3]) // 2)); time.sleep(2); return b
        sh("input swipe 450 1300 450 600 300"); time.sleep(1)
    sys.exit(f"file manager: '{name}' not found")

def act_fm(run, pkg):
    """Control C: delete through a file-manager app (Fossify File Manager: delete + MediaScanner rescan)."""
    ver = re.search(r"versionName=(\S+)", sh(f"dumpsys package {FM}")).group(1)
    sh(f"appops set {FM} MANAGE_EXTERNAL_STORAGE allow")
    launch(FM)
    home = next((b for t, d, i, b, c in ui.nodes() if i == "go_home"), None)
    if home:
        sh("input tap %d %d" % ((home[0] + home[2]) // 2, (home[1] + home[3]) // 2)); time.sleep(2)
    fm_item("Documents"); fm_item("DF_Test")
    n = len(left())
    first = next(b for t, d, i, b, c in ui.nodes() if t.startswith("DF_") and i == "item_name")
    x, y = (first[0] + first[2]) // 2, (first[1] + first[3]) // 2
    sh(f"input swipe {x} {y} {x} {y} 900"); time.sleep(1.5)
    sh("input tap 856 112"); time.sleep(1.5)  # overflow menu of the selection bar (bar is not in the UI dump)
    sh("input swipe 670 1100 670 300 300"); time.sleep(1)
    ui.tap("Select all"); time.sleep(1.5)
    sh("input tap 580 112"); time.sleep(1.5)  # trash icon
    msg = " ".join(t for t, d, i, b, c in ui.nodes() if i == "message")
    if f"delete {n} items" not in msg:
        sys.exit(f"file manager: unexpected confirm dialog '{msg}'")
    ui.tap("Yes"); time.sleep(5)
    sh(f"am force-stop {FM}")
    log(run, f"examiner: Fossify File Manager {ver}: Documents > DF_Test > long-press > Select all ({n}) > Delete > '{msg}' > Yes")

def act_benign(run, pkg):
    """Control D: no deletion; an unrelated app runs for about 10 s."""
    ver = re.search(r"versionName=(\S+)", sh(f"dumpsys package {BENIGN}")).group(1)
    launch(BENIGN); time.sleep(6)
    sh("input keyevent HOME"); sh(f"am force-stop {BENIGN}")
    log(run, f"examiner: launched Fossify Clock {ver} for ~10 s, then HOME and force-stop; no file deleted")

def act_ashes(run, pkg):
    ver = re.search(r"versionName=(\S+)", sh(f"dumpsys package {pkg}")).group(1)
    sh(f"pm grant {pkg} android.permission.POST_NOTIFICATIONS")
    launch(pkg)
    n = len(left())
    ui.tap("Choose files to shred"); time.sleep(2)
    ui.tap("Show roots"); time.sleep(2)
    sh("input tap 240 826"); time.sleep(2)  # drawer entry "Farazs Galaxy A55" (drawer items are not in the UI dump)
    tap_title("Documents"); tap_title("DF_Test")
    first = next(b for t, d, i, b, c in ui.nodes() if t.startswith("DF_") and i == "title")
    x, y = (first[0] + first[2]) // 2, (first[1] + first[3]) // 2
    sh(f"input swipe {x} {y} {x} {y} 900"); time.sleep(1)
    ui.tap("More options"); time.sleep(1); ui.tap("Select all"); time.sleep(1); ui.tap("Select"); time.sleep(2)
    ui.tap("Choose a method"); time.sleep(1.5); ui.tap("1-Pass"); time.sleep(1); ui.tap("Continue"); time.sleep(2)
    for _ in range(2):
        sh("input swipe 450 1300 450 300 400"); time.sleep(1)
    field = next(b for t, d, i, b, c in ui.nodes() if "Type" in t and "confirm" in t.lower() or i == "confirm_input")
    sh("input tap %d %d" % ((field[0] + field[2]) // 2, (field[1] + field[3]) // 2))
    sh(f"input text {n}"); sh("input keyevent BACK"); time.sleep(1)
    ui.tap(f"Shred {n} files permanently")
    log(run, f"examiner: Ashes {ver} UI: picker > device root > Documents > DF_Test > select all ({n}) > 1-Pass > typed {n} > Shred")
    time.sleep(15)

def act_extirpater(run, pkg, max_s=600, min_free_gb=30):
    """Time-boxed. Stop at max_s or when the guest has < min_free_gb free: filling /data almost completely made this
    emulator hang once (see DECISIONS.md). The app's own 'used' label does not refresh, so df is used."""
    ver = re.search(r"versionName=(\S+)", sh(f"dumpsys package {pkg}")).group(1)
    act_rm(run, pkg)
    launch(pkg)
    free = lambda: int(sh("df -k /data | tail -1").split()[3]) // (1 << 20)
    f0 = free()
    ui.tap("START")
    log(run, f"examiner: Extirpater {ver} START on primary storage (time-boxed: stop at {max_s} s or < {min_free_gb} GB free; "
             f"free at start {f0} GB)")
    t0, st, fmin = time.time(), "", f0
    while time.time() - t0 < max_s:
        time.sleep(5)
        fmin = min(fmin, free())
        st = " ".join(t for t, d, i, b, c in ui.nodes() if i == "txtStatusPrimary")
        # stop only on time or space: a status-based exit ended ext18up_r1 on one empty UI read while the app kept writing
        if fmin < min_free_gb:
            break
    if "Erasing" in st or not st:
        b = next((b for t, d, i, b, c in ui.nodes() if i == "btnPrimary"), None)
        if b:
            sh("input tap %d %d" % ((b[0] + b[2]) // 2, (b[1] + b[3]) // 2)); time.sleep(8)
    st2 = " ".join(t for t, d, i, b, c in ui.nodes() if i == "txtStatusPrimary")
    # the status label is stale (ext16_r1 said 'Erasing' after a stop that worked), so judge by free space instead
    f1 = free(); time.sleep(20)
    if free() < f1:  # still filling: kill it rather than let it fill the guest
        sh(f"am force-stop {pkg}"); time.sleep(3)
        log(run, f"examiner: guest free still falling 20 s after the stop tap ({f1} -> {free()} GB); force-stopped Extirpater")
    log(run, f"Extirpater {ver}: ran {round(time.time() - t0)} s; guest free {f0} GB at start, minimum {fmin} GB "
             f"(~{f0 - fmin} GB written); status before stop '{st}', after '{st2}'; "
             f"cache entries now {sh(f'ls /data/data/{pkg}/cache | wc -l').strip()}")
    for _ in range(60):  # let the app delete its fill files before the next step
        if free() >= f0 - 1:
            break
        if free() < min_free_gb:
            sh(f"am force-stop {pkg}"); log(run, f"examiner: guest free < {min_free_gb} GB during cleanup wait; force-stopped")
            break
        time.sleep(5)
    log(run, f"guest free after cleanup wait: {free()} GB; app cache now {sh(f'du -sh /data/data/{pkg}/cache').split()[0]}")

# ------------------------------------------------------------- one run
def main():
    run, action, pkg = sys.argv[1:4]
    full_pre, full_post = "--full-pre" in sys.argv, "--full-post" in sys.argv
    stale = [x for x in sh(f"ls {DIR} 2>/dev/null").split() if x]
    sh(f"rm -f {DIR}/*")  # earlier runs' files that a wiper kept in place
    print(dfx("testfiles", run, "--real"))
    if stale:
        log(run, f"examiner: emptied test folder before push ({len(stale)} file(s) left by earlier runs removed with rm)")
    log(run, f"start run {run}: action={action} package={pkg} ({sh(f'dumpsys package {pkg}').count('versionName')} pkg records, "
             f"{re.search(r'versionName=(\S+)', sh(f'dumpsys package {pkg}')).group(1)})")
    log(run, "examiner: pushed test files (dfx testfiles --real)")
    print(dfx("rawscan", run, "--label", "pre", *(["--full"] if full_pre else [])))
    log(run, f"rawscan pre{' (whole filesystem)' if full_pre else ''} done")
    stamp = sh("date +%s").strip()
    globals()[f"act_{action}"](run, pkg)
    log(run, f"files left in test folder: {len(left())}")
    print(dfx("rawscan", run, "--label", "post", *(["--full"] if full_post else [])))
    log(run, f"rawscan post{' (whole filesystem)' if full_post else ''} done")
    thumbs = sh(f"find /data/media/0 -path '*/.thumbnails/*' -type f -newermt @{stamp} 2>/dev/null | wc -l").strip()
    log(run, f"thumbnail files created since push: {thumbs}")
    print(dfx("acquire", run, pkg, "--sdcard", *SDCARD))
    log(run, "acquired (dfx acquire --sdcard " + " ".join(SDCARD) + ")")
    print(dfx("traces", run)); print(dfx("sources", run)); print(dfx("schema", run))
    log(run, "traces, sources, schema done")

if __name__ == "__main__":
    main()
