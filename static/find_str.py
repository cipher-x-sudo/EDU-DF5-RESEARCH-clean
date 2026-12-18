"""Helper: decompile methods that reference a string (regex) or a method (class->name) in an APK.
Usage: python -I find_str.py <apk-stem> <regex> [--method Lcls;->name]"""
import re, sys
sys.path.insert(0, "E:/DF/work/pylib_ag")
from loguru import logger; logger.remove()
from androguard.misc import AnalyzeAPK
from androguard.decompiler.decompile import DvMethod

stem, pat = sys.argv[1], sys.argv[2]
a, ds, dx = AnalyzeAPK(f"E:/DF/apks/{stem}.apk")
seen = set()
if pat.startswith("C:"):  # every method of one class
    targets = [m for m in dx.find_methods(classname=re.escape(pat[2:]) + "$")]
elif pat.startswith("M:"):  # exact method(s) by Lclass;->name
    cls, name = pat[2:].split("->")
    targets = [m for m in dx.find_methods(classname=re.escape(cls) + "$", methodname="^" + re.escape(name) + "$")]
else:
    targets = []
    for sa in dx.find_strings(pat):
        for _, m in sa.get_xref_from():
            targets.append(m)
for ma in targets:
    sig = f"{ma.class_name}->{ma.name}{ma.descriptor}"
    if sig in seen or ma.is_external():
        continue
    seen.add(sig)
    print("//////", sig)
    try:
        dv = DvMethod(ma); dv.process(doAST=False); print(dv.get_source())
    except Exception as e:
        print("decompile failed", e)
