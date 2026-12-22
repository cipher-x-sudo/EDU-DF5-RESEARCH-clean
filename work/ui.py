"""Experiment helper: drive the emulator UI. ui.py dump | tap TEXT | tapxy X Y | shot NAME"""
import os, re, subprocess, sys, time

S = ["adb", "-s", os.environ.get("ANDROID_SERIAL", "127.0.0.1:16384")]

def run(*a):
    return subprocess.run(S + list(a), capture_output=True).stdout

def nodes():
    run("shell", "uiautomator", "dump", "/data/local/tmp/ui.xml")
    x = run("exec-out", "cat", "/data/local/tmp/ui.xml").decode("utf-8", "replace")
    out = []
    for n in re.findall(r"<node [^>]*>", x):
        g = lambda k: (re.search(k + r'="([^"]*)"', n) or [0, ""])[1]
        b = list(map(int, re.findall(r"\d+", g("bounds"))))
        out.append((g("text"), g("content-desc"), g("resource-id").split("/")[-1], b, g("clickable") == "true"))
    return out

def dump():
    for t, d, i, b, c in nodes():
        if t or d or c:
            print(f"{t[:50]!r} | {d[:40]!r} | {i} | {b} {'click' if c else ''}")

def tap(label):
    for t, d, i, b, c in nodes():
        if label in (t, d) or (label.startswith("~") and label[1:].lower() in (t + d).lower()):
            x, y = (b[0] + b[2]) // 2, (b[1] + b[3]) // 2
            run("shell", "input", "tap", str(x), str(y))
            print(f"tapped {label!r} at {x},{y}")
            time.sleep(1.5)
            return
    sys.exit(f"not found: {label}")

if __name__ == "__main__":
    cmd = sys.argv[1]
    if cmd == "dump": dump()
    elif cmd == "tap": tap(sys.argv[2])
    elif cmd == "tapxy": run("shell", "input", "tap", sys.argv[2], sys.argv[3]); time.sleep(1.5)
    elif cmd == "shot": open(f"work/{sys.argv[2]}.png", "wb").write(run("exec-out", "screencap", "-p"))
