"""Second pass: scale the fictional profile to a full year (Jan-Dec 2026) and real-phone volume.

python work/populate_more.py stage      # photos (4000x3000), videos (ffmpeg), Wikipedia PDFs
python work/populate_more.py push
python work/populate_more.py providers  # ~120 contacts, ~1200 SMS, ~700 calls, ~40 events (slow, ~30 min)
Appends everything to scenario/ground_truth.json.
"""
import datetime as dt, json, random, shutil, subprocess, sys, urllib.request
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import populate as P

random.seed(777)
STAGE = P.ROOT / "work" / "device_fill_more"
FFMPEG = shutil.which("ffmpeg") or str(next(Path.home().glob("AppData/Local/Microsoft/WinGet/Packages/Gyan.FFmpeg*/*/bin/ffmpeg.exe")))
YEAR_START = dt.datetime(2026, 1, 1, tzinfo=P.PKT)
YEAR_END = dt.datetime(2026, 9, 14, 23, 0, tzinfo=P.PKT)   # first pass already covers 15 Sep - 15 Dec

FIRST = ["Ahmed", "Ali", "Hassan", "Usama", "Bilal", "Hamza", "Saad", "Umer", "Faisal", "Asad", "Shoaib", "Junaid", "Adeel",
         "Nabeel", "Rehan", "Talha", "Waleed", "Zeeshan", "Ayesha", "Fatima", "Maryam", "Zainab", "Hina", "Rabia", "Sadia",
         "Mehwish", "Iqra", "Amna", "Sobia", "Kiran", "Noman", "Kashif", "Arslan", "Haris", "Sameer", "Yasir", "Fahad"]
LAST = ["Khan", "Malik", "Butt", "Chaudhry", "Qureshi", "Sheikh", "Raza", "Abbasi", "Awan", "Mirza", "Siddiqui", "Hashmi",
        "Iqbal", "Javed", "Aslam", "Rana", "Bhatti", "Gillani", "Shah", "Niazi"]
TAGS = ["", "", "", " Uni", " Office", " Gym", " Cousin", " Neighbour", " Cricket", " Lahore"]
WIKI = ["Islamabad", "Rawalpindi", "Murree", "Faisal_Mosque", "Margalla_Hills_National_Park", "Procurement",
        "Supply_chain_management", "Pakistan_national_cricket_team", "Pakistan_Super_League", "Public_procurement",
        "Inventory_management", "Lahore", "Naran", "Hunza_Valley", "Biryani"]

FILES = []

def record(path, when, kind, source="generated"):
    p = STAGE / path
    import os, hashlib
    os.utime(p, (when.timestamp(), when.timestamp()))
    FILES.append({"path": "/sdcard/" + path, "mtime": when.isoformat(), "size": p.stat().st_size,
                  "sha256": hashlib.sha256(p.read_bytes()).hexdigest(), "sensitive": False, "kind": kind, "source": source})

def stage():
    if STAGE.exists():
        sys.exit(f"{STAGE} exists; delete it to re-stage")
    P.STAGE = STAGE                         # reuse P.exif_jpeg writing into this tree
    cache = P.ROOT / "work" / "picsum_cache_big"
    cache.mkdir(parents=True, exist_ok=True)
    ids = [i for i in range(100, 520) if i not in (105, 138, 148, 150, 205, 207, 224, 226, 245, 246, 262, 285, 286, 298, 303,
                                                    332, 333, 346, 359, 394, 414, 422, 438, 462, 463, 470, 489)]
    random.shuffle(ids)
    places = list(P.PLACES) + ["home", "home", "office"]
    P.PLACES.update({"lahore": (31.5880, 74.3107), "naran": (34.9089, 73.6507)})
    trips = {"lahore": (dt.datetime(2026, 3, 20, tzinfo=P.PKT), 3), "naran": (dt.datetime(2026, 6, 14, tzinfo=P.PKT), 4)}
    photos = []
    for k, pid in enumerate(ids[:250]):
        place, when = random.choice(places), P.rand_time(YEAR_START, YEAR_END, (8, 22))
        for t, (d0, days) in trips.items():
            if k % 9 == ["lahore", "naran"].index(t):
                place, when = t, d0 + dt.timedelta(days=random.randint(0, days - 1), hours=random.randint(9, 20), minutes=random.randint(0, 59))
        src = cache / f"{pid}.jpg"
        if not src.exists():
            try:
                urllib.request.urlretrieve(f"https://picsum.photos/id/{pid}/{random.choice(['4000/3000', '3000/4000'])}", src)
            except Exception as e:
                print("skip", pid, e)
                continue
        path = f"DCIM/Camera/{when.strftime('%Y%m%d_%H%M%S')}.jpg"
        if (STAGE / path).exists():
            continue
        P.exif_jpeg(P.Image.open(src), path, when, place)
        record(path, when, f"photo ({place})", f"picsum id {pid}")
        photos.append((path, when, place))
    print(f"{len(photos)} photos")

    # videos: 12 short clips made from the photos (pan/zoom), with GPS + creation time like a phone camera
    for i in range(12):
        path, when, place = random.choice(photos)
        when += dt.timedelta(minutes=2)
        out = f"DCIM/Camera/{when.strftime('%Y%m%d_%H%M%S')}.mp4"
        lat, lon = P.PLACES[place]
        dur = random.choice([8, 12, 20, 30])
        subprocess.run([FFMPEG, "-y", "-loglevel", "error", "-loop", "1", "-i", str(STAGE / path),
                        "-f", "lavfi", "-i", f"anoisesrc=d={dur}:c=pink:a=0.02",
                        "-vf", f"scale=1920:-2,zoompan=z='min(zoom+0.0008,1.2)':d={dur * 30}:s=1920x1080:fps=30",
                        "-t", str(dur), "-c:v", "libx264", "-pix_fmt", "yuv420p", "-b:v", "6M", "-c:a", "aac", "-shortest",
                        "-metadata", f"creation_time={when.astimezone(dt.timezone.utc).strftime('%Y-%m-%dT%H:%M:%S.000000Z')}",
                        "-metadata", f"location={lat:+.4f}{lon:+.4f}/", "-metadata", "com.android.version=15",
                        "-metadata", "com.android.manufacturer=samsung", "-metadata", "com.android.model=SM-A556E",
                        str(STAGE / out)], check=True)
        record(out, when, f"video {dur}s ({place})", "rendered from photo with ffmpeg")
    print("videos done")

    # real PDFs from Wikipedia (CC BY-SA), as if saved from the browser
    for name in WIKI:
        path = f"Download/{name}.pdf"
        (STAGE / "Download").mkdir(parents=True, exist_ok=True)
        try:
            req = urllib.request.Request(f"https://en.wikipedia.org/api/rest_v1/page/pdf/{name}", headers={"User-Agent": "df-course-project/1.0"})
            (STAGE / path).write_bytes(urllib.request.urlopen(req, timeout=120).read())
        except Exception as e:
            print("skip pdf", name, e)
            continue
        record(path, P.rand_time(YEAR_START, P.END), "pdf (Wikipedia article)", f"en.wikipedia.org/{name}")
    print(f"staged {len(FILES)} files")

def providers():
    used = {c[1] for c in P.CONTACTS}
    contacts = []
    while len(contacts) < 120:
        num = f"+92{random.choice([300, 301, 302, 303, 311, 312, 313, 321, 322, 331, 333, 334, 345, 346])}556{random.randint(0, 9999):04d}"
        name = f"{random.choice(FIRST)} {random.choice(LAST)}{random.choice(TAGS)}"
        if num not in used and name not in {c[0] for c in contacts}:
            used.add(num)
            contacts.append((name, num, random.choices(["friend", "work", "service", "family"], [5, 3, 2, 1])[0], None))
    P.CONTACTS[:] = contacts                # provider_script iterates P.CONTACTS
    P.STORY_SMS[:] = []
    P.STORY_CALLS[:] = []
    P.EVENTS[:] = [(t, (YEAR_START + dt.timedelta(days=random.randint(0, 255))).strftime("%Y-%m-%d") + f" {h:02d}:00", m, loc)
                   for t, h, m, loc in [("Gym", 19, 60, "Gym F-10"), ("Team lunch", 13, 60, "Blue Area"),
                                        ("Cricket match", 16, 180, "F-9 ground"), ("Car service", 10, 120, "Mechanic Akram"),
                                        ("Vendor visit", 11, 90, "I-9 Industrial Area"), ("Doctor", 17, 30, "Dr. Khalid Clinic"),
                                        ("Shaadi - cousin", 20, 240, "Rawalpindi"), ("Electricity bill due", 9, 15, ""),
                                        ("Monthly report", 10, 120, "Office")] for _ in range(4)]
    P.START, P.END = YEAR_START, YEAR_END
    # both old + new contacts talk during Jan-Sep; old contact list kept for message variety
    script, data = P.provider_script()
    script = script.replace("--bind calendar_displayName:s:Personal", "--bind calendar_displayName:s:Work")
    # add more traffic from the original circle (family/friends/work) over Jan-Sep
    return script, data

def adb(*a):
    return P.adb(*a)

def main():
    step = sys.argv[1]
    gt_path = P.OUT / "ground_truth.json"
    gt = json.loads(gt_path.read_text(encoding="utf-8"))
    if step == "stage":
        stage()
        gt["files"] += FILES
    elif step == "push":
        for top in sorted(p.name for p in STAGE.iterdir()):
            adb("push", str(STAGE / top), "/sdcard/")
        print(adb("shell", "find /sdcard/ -type f -not -path '*/Android/*' | wc -l").strip(), "user files on device")
    elif step == "providers":
        orig = list(P.CONTACTS)
        script, data = providers()
        # second batch: the original circle over Jan-Sep (no new contact rows)
        P.CONTACTS[:] = orig
        P.EVENTS[:] = []
        s2, d2 = P.provider_script()
        s2 = "\n".join(l for l in s2.splitlines() if "raw_contacts" not in l and "com.android.contacts/data" not in l
                       and "calendars" not in l)
        p = P.ROOT / "work" / "providers_more.sh"
        p.write_text(script + "\n" + s2.split("\n", 2)[2], encoding="utf-8", newline="\n")
        adb("push", str(p), "/data/local/tmp/providers_more.sh")
        print(adb("shell", "sh /data/local/tmp/providers_more.sh 2>&1 | tail -3; rm /data/local/tmp/providers_more.sh").strip())
        for k in ("contacts", "sms", "calls", "events"):
            gt[k] += data[k] + (d2[k] if k in ("sms", "calls") else [])
    gt_path.write_text(json.dumps(gt, indent=2, ensure_ascii=False), encoding="utf-8")
    print("ground truth updated")

if __name__ == "__main__":
    main()
