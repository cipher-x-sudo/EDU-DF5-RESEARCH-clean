"""Run a command and save its real output as a terminal-style PNG (for the report).
python work/termshot.py NAME "command"        -> scenario/screens/NAME.png
python work/termshot.py NAME "command" --from-file LOG   (show an earlier command with its saved output)
"""
import subprocess, sys
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

name, cmd = sys.argv[1], sys.argv[2]
if "--from-file" in sys.argv:
    out = Path(sys.argv[sys.argv.index("--from-file") + 1]).read_text(encoding="utf-8", errors="replace")
else:
    r = subprocess.run([r"C:\Program Files\Git\usr\bin\bash.exe", "-lc", "cd /e/DF; export MSYS_NO_PATHCONV=1 PYTHONIOENCODING=utf-8; " + cmd],
                       capture_output=True, text=True, encoding="utf-8", errors="replace", cwd="E:/DF")
    out = r.stdout + r.stderr
lines = [f"$ {cmd}"] + out.rstrip("\n").splitlines()
lines = [l.expandtabs(4)[:150] for l in lines][:70]
try:
    font = ImageFont.truetype("C:/Windows/Fonts/consola.ttf", 18)
except OSError:
    font = ImageFont.load_default()
cw, lh = font.getbbox("M")[2], 24
w = max(900, 40 + cw * max(len(l) for l in lines))
h = 60 + lh * len(lines) + 20
im = Image.new("RGB", (w, h), (12, 12, 12))
d = ImageDraw.Draw(im)
d.rectangle([0, 0, w, 34], fill=(32, 32, 32))
for i, c in enumerate([(255, 95, 86), (255, 189, 46), (39, 201, 63)]):
    d.ellipse([14 + i * 22, 11, 26 + i * 22, 23], fill=c)
d.text((90, 8), "Git Bash - E:\\DF", fill=(200, 200, 200), font=font)
for i, l in enumerate(lines):
    d.text((20, 50 + i * lh), l, fill=(249, 241, 165) if i == 0 else (204, 204, 204), font=font)
rel = f"{name}.png" if "/" in name else f"scenario/screens/{name}.png"  # NAME may be a path like results/screens/x
(Path("E:/DF") / rel).parent.mkdir(parents=True, exist_ok=True)
im.save(Path("E:/DF") / rel)
print(f"saved {rel} ({len(lines)} lines)")
