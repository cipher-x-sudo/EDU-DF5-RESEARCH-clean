"""Populate the emulator with a realistic, fully fictional user profile + insider-leak storyline.

Everything here is invented (names, numbers, companies). Photos come from picsum.photos (Unsplash licence).
Run from E:\\DF:  python work/populate.py [stage|push|providers|all]
Writes the ground truth to scenario/ground_truth.json.
"""
import datetime as dt, hashlib, json, os, random, subprocess, sys, urllib.request
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent / "pylib"))
from PIL import Image, ImageDraw, ImageFont
import docx, openpyxl

random.seed(2026)
ROOT = Path(__file__).resolve().parent.parent
STAGE = ROOT / "work" / "device_fill"          # mirror of /sdcard
OUT = ROOT / "scenario"
SERIAL = "127.0.0.1:16384"
PKT = dt.timezone(dt.timedelta(hours=5))
START, END = dt.datetime(2026, 9, 15, tzinfo=PKT), dt.datetime(2026, 12, 15, 22, 0, tzinfo=PKT)
CONTENT = "CLASSPATH=/system/framework/content.jar app_process32 /system/bin com.android.commands.content.Content"

def T(s):
    return dt.datetime.strptime(s, "%Y-%m-%d %H:%M").replace(tzinfo=PKT)

def ms(d):
    return int(d.timestamp() * 1000)

def rand_time(a=None, b=None, hours=(8, 23)):
    a, b = a or START, b or END   # read globals at call time so a second pass can change the range
    d = a + dt.timedelta(seconds=random.randint(0, int((b - a).total_seconds())))
    return d.replace(hour=random.randint(*hours), minute=random.randint(0, 59), second=random.randint(0, 59))

# ------------------------------------------------------------------ persona and contacts
PERSONA = {"name": "Faraz Ahmed", "age": 27, "job": "Procurement Officer, Margalla Traders (Pvt) Ltd, Blue Area, Islamabad",
           "home": "G-11/2, Islamabad", "own_number": "+923335550100", "device_name": "Faraz's Galaxy A55"}

CONTACTS = [  # name, number, group, email
    ("Ammi", "+923005550111", "family", None), ("Abbu", "+923005550112", "family", None),
    ("Sana Ahmed", "+923215550113", "family", "sana.ahmed.fict@example.com"), ("Bilal Ahmed", "+923455550114", "family", None),
    ("Usman Tariq", "+923015550121", "friend", None), ("Hamza Malik", "+923335550122", "friend", None),
    ("Ali Raza", "+923125550123", "friend", None), ("Zain Abbas", "+923215550124", "friend", None),
    ("Daniyal Khan", "+923455550125", "friend", None), ("Hira Saleem", "+923335550126", "friend", None),
    ("Tariq Mehmood (Manager)", "+923005550131", "work", "tariq.m@margalla-traders.example"),
    ("Ayesha HR", "+923215550132", "work", "hr@margalla-traders.example"),
    ("Imran Accounts", "+923335550133", "work", "accounts@margalla-traders.example"),
    ("Nadia Procurement", "+923455550134", "work", None), ("Shahid Store", "+923015550135", "work", None),
    ("Waqas Driver", "+923125550136", "work", None),
    ("Kamran Apex", "+923335550141", "apex", "kamran.h@apex-supplies.example"),
    ("K 2", "+923455550142", "apex", None),
    ("Dr. Khalid Clinic", "+923005550151", "service", None), ("Landlord Rashid", "+923215550152", "service", None),
    ("Pizza Point G-11", "+923335550153", "service", None), ("Gym F-10", "+923455550154", "service", None),
    ("Mechanic Akram", "+923015550155", "service", None), ("Rizwan Cousin", "+923125550156", "family", None),
    ("Fatima Khala", "+923005550157", "family", None), ("Saad University", "+923215550158", "friend", None),
    ("Omer Bhai", "+923335550159", "friend", None), ("Tailor Nasir", "+923455550160", "service", None),
]
NUM = {c[0]: c[1] for c in CONTACTS}
SERVICE_SENDERS = ["MargallaBank", "8558", "JazzInfo", "DarazPK"]

DIALOGS = {
    "family": [[("in", "Beta khana kha liya?"), ("out", "Ji Ammi, abhi khaya")],
               [("in", "Sunday ko sab ghar aa rahe hain, tum bhi aana"), ("out", "Ji in sha Allah")],
               [("out", "Ammi ki dawai le aaya hoon"), ("in", "Jazak Allah beta")],
               [("in", "Bijli ka bill jama karwa diya?"), ("out", "Kal karwa doon ga")],
               [("in", "Sana ki sagai ki date fix ho gayi, 20 December"), ("out", "Mashallah! Main chutti le loon ga")],
               [("out", "Raste mein hoon, 20 minute"), ("in", "Theek hai")]],
    "friend": [[("in", "Yaar aaj F-9 chalein? Walk karte hain"), ("out", "Done, 6 baje")],
               [("in", "Match dekha? Kya game thi"), ("out", "Haan yaar last over insane tha")],
               [("out", "Chai pe chalein?"), ("in", "Haan 10 min mein neeche aa")],
               [("in", "Bro 5k udhaar de sakta? Salary pe wapas"), ("out", "Bhej diye")],
               [("in", "Weekend pe Murree ka plan hai"), ("out", "Main in hoon")],
               [("in", "Centaurus mein movie? Night show"), ("out", "Kal pakka")]],
    "work": [[("in", "Faraz, vendor list update kar ke bhej dena"), ("out", "Ji sir, shaam tak")],
             [("in", "Meeting 11 baje conference room mein"), ("out", "Ok sir")],
             [("out", "Sir PO approve ho gaya?"), ("in", "Kal tak ho jaye ga")],
             [("in", "Quotation files shared drive pe daal do"), ("out", "Done")],
             [("in", "Gari 9 baje gate pe hogi"), ("out", "Ok")]],
    "service": [[("in", "Aap ki appointment kal 5 baje confirm hai")],
                [("out", "Rent transfer kar diya hai"), ("in", "Mil gaya, shukriya")],
                [("in", "Order dispatch ho gaya, 30 minute mein pohanch jaye ga")]],
}
SERVICE_SMS = ["Your Margalla Bank OTP is {n}. Do not share it with anyone.",
               "Margalla Bank - PKR {a} debited from A/C ****4471 at DARAZ.PK",
               "Jazz - Aap ka 30GB monthly bundle subscribe ho gaya hai.",
               "Your Daraz order #{n} has been shipped."]

# the storyline (fixed timestamps); "in" = received by Faraz
STORY_SMS = [
    ("Kamran Apex", "2026-10-28 21:14", "in", "Faraz bhai, Apex ki taraf se salam. Q4 tender ki details mil sakti hain? Aap ka khayal rakhenge"),
    ("Kamran Apex", "2026-10-28 21:40", "out", "Risky hai yaar. Sochta hoon"),
    ("Kamran Apex", "2026-11-12 19:05", "in", "Final bids kab tak lock honge?"),
    ("Kamran Apex", "2026-11-12 19:22", "out", "Next week. File bhej doon ga, email pe nahi"),
    ("Kamran Apex", "2026-11-19 22:10", "out", "Bids ki summary bana li hai, Download mein hai"),
    ("Kamran Apex", "2026-11-20 23:02", "out", "Kal F-9 park, shaam 5 baje"),
    ("Kamran Apex", "2026-11-20 23:05", "in", "Theek. Payment 2 hisson mein, pehla kal"),
    ("MargallaBank", "2026-11-21 20:31", "in", "Margalla Bank - PKR 125,000 credited to A/C ****4471 via IBFT from K HUSSAIN. Bal PKR 191,240"),
    ("K 2", "2026-11-26 18:44", "in", "Is number pe baat karna ab. Doosra hissa bid result ke baad"),
    ("Ayesha HR", "2026-12-03 16:20", "in", "Faraz, internal audit team kal se procurement files check karegi. Please cooperate."),
    ("K 2", "2026-12-04 21:12", "out", "Audit shuru ho raha hai. Sab saaf karna hoga"),
    ("K 2", "2026-12-04 21:20", "in", "Phone saaf kar lo. Normal delete se recover ho jata hai, koi shredder app use karo"),
    ("K 2", "2026-12-04 21:24", "out", "Ok, kar deta hoon"),
    ("Tariq Mehmood (Manager)", "2026-12-05 10:02", "in", "Faraz, Q4 bids ki original file audit team ko chahiye, 3 baje tak"),
]
STORY_CALLS = [  # contact, time, type(1 in 2 out 3 missed), seconds
    ("Kamran Apex", "2026-10-27 20:48", 1, 192), ("Kamran Apex", "2026-11-12 19:30", 2, 311),
    ("Kamran Apex", "2026-11-20 22:55", 2, 128), ("Kamran Apex", "2026-11-21 16:40", 3, 0),
    ("Kamran Apex", "2026-11-21 16:52", 1, 245), ("K 2", "2026-11-26 18:40", 1, 66),
    ("K 2", "2026-12-04 21:05", 2, 437), ("K 2", "2026-12-05 08:15", 1, 180),
    ("Ayesha HR", "2026-12-03 16:25", 1, 95),
]
EVENTS = [  # title, start, minutes, location
    ("Vendor meeting - stationery", "2026-09-22 11:00", 60, "Margalla Traders, Blue Area"),
    ("Sana birthday", "2026-10-09 20:00", 120, "Home"),
    ("Gym", "2026-10-14 19:00", 60, "Gym F-10"), ("Dentist", "2026-10-30 17:00", 30, "Dr. Khalid Clinic"),
    ("Q4 tender - bids opening prep", "2026-11-17 10:00", 90, "Conference room"),
    ("Meet K", "2026-11-21 17:00", 45, "F-9 Park, gate 3"),
    ("Q4 tender submission deadline", "2026-11-25 12:00", 60, "Margalla Traders"),
    ("Internal audit - procurement", "2026-12-04 09:00", 480, "Margalla Traders"),
    ("Murree trip", "2026-11-29 07:00", 600, "Murree"),
    ("Sana engagement", "2026-12-20 19:00", 240, "Marquee, Kashmir Highway"),
]

# ------------------------------------------------------------------ files
PLACES = {"home": (33.6687, 72.9989), "office": (33.7096, 73.0551), "f9park": (33.7006, 73.0247),
          "faisal": (33.7295, 73.0372), "damanekoh": (33.7400, 73.0566), "centaurus": (33.7077, 73.0498),
          "murree": (33.9070, 73.3943)}
PICSUM_IDS = [10, 11, 13, 14, 15, 16, 17, 18, 19, 20, 22, 24, 27, 28, 29, 37, 39, 42, 48, 49, 54, 55, 56, 57, 58,
              59, 60, 61, 62, 63, 64, 65, 67, 68, 69, 70, 71, 72, 74, 75]
FILES = []   # ground-truth records

def record(path, when, sensitive=False, kind="", source="generated"):
    p = STAGE / path
    os.utime(p, (when.timestamp(), when.timestamp()))
    FILES.append({"path": "/sdcard/" + path.replace("\\", "/"), "mtime": when.isoformat(), "size": p.stat().st_size,
                  "sha256": hashlib.sha256(p.read_bytes()).hexdigest(), "sensitive": sensitive, "kind": kind, "source": source})

def exif_jpeg(img, path, when, place):
    lat, lon = PLACES[place]
    lat += random.uniform(-0.0015, 0.0015); lon += random.uniform(-0.0015, 0.0015)
    ex = Image.Exif()
    ex[0x010F], ex[0x0110], ex[0x0131] = "samsung", "SM-A556E", "A556EXXU4AYD1"
    ex[0x0132] = when.strftime("%Y:%m:%d %H:%M:%S")
    sub = ex.get_ifd(0x8769)
    sub[0x9003] = sub[0x9004] = when.strftime("%Y:%m:%d %H:%M:%S")
    sub[0x9011] = "+05:00"
    gps = ex.get_ifd(0x8825)
    dms = lambda v: (float(int(v)), float(int(v * 60 % 60)), round(v * 3600 % 60, 2))
    gps[1], gps[2], gps[3], gps[4] = "N", dms(lat), "E", dms(lon)
    (STAGE / path).parent.mkdir(parents=True, exist_ok=True)
    img.convert("RGB").save(STAGE / path, "JPEG", quality=88, exif=ex)
    return lat, lon

def font(size):
    for f in ("arial.ttf", "C:/Windows/Fonts/arial.ttf"):
        try:
            return ImageFont.truetype(f, size)
        except OSError:
            pass
    return ImageFont.load_default()

def render_text_image(lines, size, bg, fg, fsize):
    im = Image.new("RGB", size, bg)
    d = ImageDraw.Draw(im)
    y = 40
    for ln in lines:
        d.text((40, y), ln, fill=fg, font=font(fsize))
        y += int(fsize * 1.5)
    return im

def stage_photos():
    cache = ROOT / "work" / "picsum_cache"
    cache.mkdir(parents=True, exist_ok=True)
    plan = []
    for i, pid in enumerate(PICSUM_IDS):
        place = random.choice(["home", "home", "office", "f9park", "faisal", "damanekoh", "centaurus"])
        when = rand_time(hours=(9, 22))
        if i in (5, 6, 7):  # Murree trip photos
            place, when = "murree", T("2026-11-29 11:00") + dt.timedelta(hours=i, minutes=random.randint(0, 50))
        plan.append((pid, place, when))
    plan.append((None, "f9park", T("2026-11-21 17:12")))   # photo at the hand-over meeting place
    for pid, place, when in plan:
        src = cache / f"{pid}.jpg"
        if pid is not None and not src.exists():
            w, h = random.choice([(1600, 1200), (1200, 1600)])
            urllib.request.urlretrieve(f"https://picsum.photos/id/{pid}/{w}/{h}", src)
        img = Image.open(src) if pid is not None else Image.open(cache / f"{PICSUM_IDS[3]}.jpg")
        path = f"DCIM/Camera/{when.strftime('%Y%m%d_%H%M%S')}.jpg"
        lat, lon = exif_jpeg(img, path, when, place)
        record(path, when, kind=f"photo ({place} {lat:.5f},{lon:.5f})", source=f"picsum id {pid}")

    # sensitive: phone photo of the bid sheet on a desk
    when = T("2026-11-18 17:22")
    im = render_text_image(["MARGALLA TRADERS - CONFIDENTIAL", "Tender MT/PROC/2026/117  (Q4 office supplies)", "",
                            "Bidder            Amount (PKR)", "Apex Supplies     18,450,000", "Crescent Traders  17,920,000",
                            "Noor Enterprises  18,105,000", "Zenith Corp       19,300,000", "", "Lowest: Crescent  -> internal target 17.9M"],
                           (1600, 1200), (238, 234, 222), (30, 30, 40), 46)
    path = f"DCIM/Camera/{when.strftime('%Y%m%d_%H%M%S')}.jpg"
    exif_jpeg(im.rotate(1.5, fillcolor=(90, 80, 70)), path, when, "office")
    record(path, when, True, "photo of confidential bid sheet")

    # sensitive: banking app screenshot of the payment
    when = T("2026-11-21 20:33")
    im = render_text_image(["Margalla Bank", "", "Funds received", "PKR 125,000", "", "From: K HUSSAIN", "IBFT Ref 6612048821",
                            "21 Nov 2026  20 31", "To: A/C ****4471 FARAZ AHMED"], (1080, 2340), (245, 247, 250), (20, 40, 80), 64)
    path = f"Pictures/Screenshots/Screenshot_{when.strftime('%Y%m%d_%H%M%S')}.png"
    (STAGE / path).parent.mkdir(parents=True, exist_ok=True)
    im.save(STAGE / path)
    record(path, when, True, "screenshot of bank transfer")
    for k in range(4):  # ordinary screenshots
        when = rand_time()
        im = render_text_image(["Cricket score", f"PAK {random.randint(150, 320)}/{random.randint(2, 9)}", "Live"] if k % 2 else
                               ["Weather Islamabad", f"{random.randint(8, 24)} C, clear"], (1080, 2340), (255, 255, 255), (0, 0, 0), 70)
        path = f"Pictures/Screenshots/Screenshot_{when.strftime('%Y%m%d_%H%M%S')}.png"
        im.save(STAGE / path)
        record(path, when, kind="screenshot")

def save_docx(path, title, paras, when, sensitive=False, kind="document"):
    d = docx.Document()
    d.core_properties.author = "Faraz Ahmed"
    d.core_properties.created = d.core_properties.modified = when.astimezone(dt.timezone.utc).replace(tzinfo=None)
    d.add_heading(title, 1)
    for p in paras:
        d.add_paragraph(p)
    (STAGE / path).parent.mkdir(parents=True, exist_ok=True)
    d.save(STAGE / path)
    record(path, when, sensitive, kind)

def save_xlsx(path, sheet, rows, when, sensitive=False, kind="spreadsheet"):
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = sheet
    for r in rows:
        ws.append(r)
    wb.properties.creator = wb.properties.lastModifiedBy = "Faraz Ahmed"
    wb.properties.created = wb.properties.modified = when.astimezone(dt.timezone.utc).replace(tzinfo=None)
    (STAGE / path).parent.mkdir(parents=True, exist_ok=True)
    wb.save(STAGE / path)
    record(path, when, sensitive, kind)

def save_pdf(path, lines, when, sensitive=False, kind="pdf"):
    im = render_text_image(lines, (1240, 1754), (255, 255, 255), (0, 0, 0), 30)
    (STAGE / path).parent.mkdir(parents=True, exist_ok=True)
    im.save(STAGE / path, "PDF", resolution=150, title=lines[0], author="Faraz Ahmed")
    record(path, when, sensitive, kind)

def save_txt(path, text, when, sensitive=False, kind="text"):
    (STAGE / path).parent.mkdir(parents=True, exist_ok=True)
    (STAGE / path).write_text(text, encoding="utf-8")
    record(path, when, sensitive, kind)

def stage_documents():
    save_docx("Documents/Faraz_Ahmed_CV.docx", "Faraz Ahmed - CV",
              ["Procurement Officer with 4 years of experience in vendor management and tendering.",
               "Education: BBA (Supply Chain), 2021.", "Experience: Margalla Traders (Pvt) Ltd, 2022 - present."],
              T("2026-09-18 22:10"))
    save_xlsx("Documents/Personal/Budget_December.xlsx", "Dec", [["Item", "PKR"], ["Rent", 45000], ["Groceries", 22000],
              ["Bills", 9800], ["Fuel", 12000], ["Ammi dawai", 6500], ["Savings", 30000]], T("2026-12-01 21:30"))
    save_pdf("Download/Electricity_Bill_Nov2026.pdf", ["IESCO - Electricity Bill", "Ref 14 14123 1234567 U", "Month: Nov 2026",
             "Units: 412", "Amount due: PKR 11,240", "Due date: 12 Dec 2026"], T("2026-12-02 09:14"))
    save_pdf("Download/Tenancy_Agreement_G11.pdf", ["TENANCY AGREEMENT", "Landlord: Rashid Hussain", "Tenant: Faraz Ahmed",
             "Premises: House 4, Street 12, G-11/2, Islamabad", "Monthly rent: PKR 45,000", "Term: 11 months from 1 Jul 2026"],
             T("2026-09-20 18:00"))
    save_docx("Documents/Work/Meeting_Minutes_Oct.docx", "Procurement meeting - 14 Oct 2026",
              ["Attendees: Tariq Mehmood, Faraz Ahmed, Nadia Iqbal.", "Agreed to float Q4 office supplies tender MT/PROC/2026/117.",
               "Bids to be submitted sealed by 25 Nov 2026."], T("2026-10-14 15:40"))
    save_xlsx("Documents/Work/Procurement_Report_Oct.xlsx", "October", [["PO", "Vendor", "Amount PKR"],
              ["PO-1182", "Noor Enterprises", 412000], ["PO-1183", "Crescent Traders", 228500], ["PO-1190", "Apex Supplies", 98000]],
              T("2026-11-02 12:05"))
    save_docx("Documents/Work/Vendor_Registration_Form.docx", "Vendor registration form",
              ["Company name:", "NTN:", "Contact person:", "Bank details:"], T("2026-09-25 10:30"))
    # ---- sensitive set (the leak) ----
    save_xlsx("Documents/Work/Confidential/Q4_Tender_Bids_FINAL.xlsx", "Bids MT-PROC-2026-117",
              [["CONFIDENTIAL - Tender MT/PROC/2026/117", None], ["Bidder", "Bid PKR"], ["Apex Supplies", 18450000],
               ["Crescent Traders", 17920000], ["Noor Enterprises", 18105000], ["Zenith Corp", 19300000],
               ["Internal estimate", 18000000]], T("2026-11-18 16:55"), True, "confidential bid sheet")
    save_xlsx("Documents/Work/Confidential/Client_Contacts_2026.xlsx", "Clients",
              [["Client", "Contact", "Annual spend PKR"], ["Federal Board (fictional)", "Mr. Anwar", 22000000],
               ["Capital Hospital (fictional)", "Ms. Rabia", 15500000], ["Metro Schools (fictional)", "Mr. Javed", 9800000]],
              T("2026-11-19 21:40"), True, "confidential client list")
    save_pdf("Download/Bid_Summary_K.pdf", ["Bid summary - MT/PROC/2026/117", "Lowest so far: Crescent 17.92M",
             "Apex must quote below 17.9M to win", "Technical score cut-off 70", "Opening date 25 Nov, 12 00"],
             T("2026-11-19 22:05"), True, "summary prepared for competitor")
    save_txt("Documents/Work/Confidential/apex_notes.txt",
             "K - Apex\n125k advance 21 Nov (IBFT)\nbaqi 125k result ke baad\nnew no. 0345-5550142\nmeet F-9 gate 3\n",
             T("2026-11-21 21:02"), True, "private notes on payment")

# ------------------------------------------------------------------ providers (contacts, sms, calls, calendar)
def q(s):
    return "'" + s.replace("'", "") + "'"

def provider_script():
    L = ["#!/system/bin/sh", "export CLASSPATH=/system/framework/content.jar",
         "C='app_process32 /system/bin com.android.commands.content.Content'"]
    gt = {"contacts": [], "sms": [], "calls": [], "events": []}
    for name, num, group, email in CONTACTS:
        acc = "--bind account_name:n: --bind account_type:n:"
        L.append(f"$C insert --uri content://com.android.contacts/raw_contacts {acc} >/dev/null 2>&1")
        L.append("R=$($C query --uri content://com.android.contacts/raw_contacts --projection _id --sort '_id DESC' 2>/dev/null | head -1 | sed 's/.*_id=//')")
        L.append(f"$C insert --uri content://com.android.contacts/data --bind raw_contact_id:i:$R --bind mimetype:s:vnd.android.cursor.item/name --bind data1:s:{q(name)}")
        L.append(f"$C insert --uri content://com.android.contacts/data --bind raw_contact_id:i:$R --bind mimetype:s:vnd.android.cursor.item/phone_v2 --bind data1:s:{num} --bind data2:i:2")
        if email:
            L.append(f"$C insert --uri content://com.android.contacts/data --bind raw_contact_id:i:$R --bind mimetype:s:vnd.android.cursor.item/email_v2 --bind data1:s:{email} --bind data2:i:2")
        gt["contacts"].append({"name": name, "number": num, "group": group, "email": email})

    sms = []
    for name, num, group, _ in CONTACTS:
        if group in ("apex",):
            continue
        n = {"family": 7, "friend": 5, "work": 5, "service": 2}[group]
        for _ in range(random.randint(n - 2, n + 2)):
            t = rand_time()
            for direction, text in random.choice(DIALOGS[group]):
                sms.append((num, t, direction, text, name))
                t += dt.timedelta(minutes=random.randint(1, 25), seconds=random.randint(0, 59))
    for _ in range(25):
        s = random.choice(SERVICE_SENDERS)
        body = random.choice(SERVICE_SMS).format(n=random.randint(100000, 999999), a=f"{random.randint(1, 30) * 500:,}")
        sms.append((s, rand_time(), "in", body, s))
    for name, t, direction, text in STORY_SMS:
        sms.append((NUM.get(name, name), T(t), direction, text, name))
    for num, t, direction, text, name in sorted(sms, key=lambda x: x[1]):
        typ = 1 if direction == "in" else 2
        L.append(f"$C insert --uri content://sms --bind address:s:{num} --bind body:s:{q(text.replace(':', ' '))} "
                 f"--bind date:l:{ms(t)} --bind date_sent:l:{ms(t) - 2000} --bind type:i:{typ} --bind read:i:1 --bind seen:i:1")
        gt["sms"].append({"contact": name, "address": num, "time": t.isoformat(), "direction": direction, "body": text})

    calls = []
    weights = {"family": 9, "friend": 6, "work": 7, "service": 2, "apex": 0}
    for name, num, group, _ in CONTACTS:
        for _ in range(weights[group]):
            typ = random.choices([1, 2, 3], [45, 45, 10])[0]
            calls.append((num, rand_time(), typ, 0 if typ == 3 else random.randint(15, 900), name))
    calls += [(NUM[n], T(t), typ, dur, n) for n, t, typ, dur in STORY_CALLS]
    for num, t, typ, dur, name in sorted(calls, key=lambda x: x[1]):
        L.append(f"$C insert --uri content://call_log/calls --bind number:s:{num} --bind date:l:{ms(t)} --bind duration:i:{dur} "
                 f"--bind type:i:{typ} --bind new:i:0 --bind name:s:{q(name)}")
        gt["calls"].append({"contact": name, "number": num, "time": t.isoformat(), "type": {1: "incoming", 2: "outgoing", 3: "missed"}[typ],
                            "seconds": dur})

    cal = "content://com.android.calendar/calendars?caller_is_syncadapter=true\\&account_name=faraz.ahmed\\&account_type=LOCAL"
    L.append(f"$C insert --uri {cal} --bind account_name:s:faraz.ahmed --bind account_type:s:LOCAL --bind name:s:Personal "
             "--bind calendar_displayName:s:Personal --bind calendar_color:i:-14575885 --bind calendar_access_level:i:700 "
             "--bind ownerAccount:s:faraz.ahmed --bind visible:i:1 --bind sync_events:i:1")
    L.append("CID=$($C query --uri content://com.android.calendar/calendars --projection _id --sort '_id DESC' 2>/dev/null | head -1 | sed 's/.*_id=//')")
    for title, start, minutes, loc in EVENTS:
        s = T(start)
        L.append(f"$C insert --uri content://com.android.calendar/events --bind calendar_id:i:$CID --bind title:s:{q(title)} "
                 f"--bind eventLocation:s:{q(loc)} --bind dtstart:l:{ms(s)} --bind dtend:l:{ms(s + dt.timedelta(minutes=minutes))} "
                 "--bind eventTimezone:s:Asia/Karachi")
        gt["events"].append({"title": title, "start": s.isoformat(), "minutes": minutes, "location": loc})
    return "\n".join(L) + "\necho PROVIDERS_DONE\n", gt

def adb(*a, check=True):
    r = subprocess.run(["adb", "-s", SERIAL, *a], capture_output=True, text=True, encoding="utf-8", errors="replace")
    if check and r.returncode:
        sys.exit(f"adb {a} failed: {r.stderr}")
    return r.stdout

def main():
    step = sys.argv[1] if len(sys.argv) > 1 else "all"
    OUT.mkdir(exist_ok=True)
    gt_path = OUT / "ground_truth.json"
    gt = json.loads(gt_path.read_text(encoding="utf-8")) if gt_path.exists() else {"persona": PERSONA}
    if step in ("stage", "all"):
        if STAGE.exists():
            sys.exit(f"{STAGE} exists; delete it to re-stage")
        stage_photos()
        stage_documents()
        gt["files"] = FILES
        print(f"staged {len(FILES)} files")
    if step in ("push", "all"):
        for top in sorted(p.name for p in STAGE.iterdir()):
            adb("push", str(STAGE / top), "/sdcard/")
        print("pushed", adb("shell", "find /sdcard/DCIM /sdcard/Documents /sdcard/Pictures /sdcard/Download -type f | wc -l").strip(), "files now on device")
    if step in ("providers", "all"):
        script, data = provider_script()
        p = ROOT / "work" / "providers.sh"
        p.write_text(script, encoding="utf-8", newline="\n")
        adb("push", str(p), "/data/local/tmp/providers.sh")
        out = adb("shell", "sh /data/local/tmp/providers.sh 2>&1 | tail -3; rm /data/local/tmp/providers.sh")
        print(out.strip())
        gt.update(data)
        adb("shell", "settings put global device_name " + q(PERSONA["device_name"]))
    gt_path.write_text(json.dumps(gt, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"ground truth -> {gt_path}")

if __name__ == "__main__":
    main()
