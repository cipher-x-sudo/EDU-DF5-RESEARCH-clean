"""Screenshot demo runs (NOT counted in any table): push test files, run one action's UI flow from r2.py,
and save a phone screenshot after every UI input. No acquisition, no rawscan.

python work/demo_shots.py RUN ACTION PKG     ->  results/screens/RUN/NN_*.png, cases/RUN/runlog.txt
"""
import os, subprocess, sys, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import r2  # noqa: E402

run, action, pkg = sys.argv[1:4]
out = os.path.join(r2.ROOT, "results", "screens", run)
os.makedirs(out, exist_ok=True)
n = [0]

def shot(tag):
    n[0] += 1
    for _ in range(3):  # screencap now and then returns nothing
        png = subprocess.run(["adb", "-s", r2.S, "exec-out", "screencap", "-p"], capture_output=True).stdout
        if png[:4] == b"\x89PNG":
            break
        time.sleep(1)
    assert png[:4] == b"\x89PNG", "screencap failed"
    with open(os.path.join(out, f"{n[0]:02d}_{tag}.png"), "wb") as f:
        f.write(png)

_sh = r2.sh
def sh(cmd):
    r = _sh(cmd)
    if cmd.startswith(("input", "am start")):
        time.sleep(1.2); shot(cmd.split()[1] if cmd.startswith("input") else "launch")
    return r
r2.sh = sh
_tap = r2.ui.tap
def tap(label):
    try:
        r = _tap(label)
    except SystemExit:  # menu still animating when the UI was dumped: one retry
        time.sleep(2); r = _tap(label)
    time.sleep(1.2); shot("tap_" + "".join(c for c in label if c.isalnum())[:20]); return r
r2.ui.tap = tap

_sh(f"rm -f {r2.DIR}/*")
print(r2.dfx("testfiles", run, "--real"))
r2.log(run, f"DEMO run for screenshots only (not counted in tables): action={action} package={pkg}")
shot("files_pushed")
getattr(r2, f"act_{action}")(run, pkg) if action != "extirpater" else r2.act_extirpater(run, pkg, max_s=int(os.environ.get("DEMO_MAX_S", 60)))
r2.log(run, f"files left in test folder: {len(r2.left())}")
shot("after")
print(f"{n[0]} screenshots -> {out}")
