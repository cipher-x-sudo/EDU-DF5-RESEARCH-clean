import sqlite3, shutil, tempfile, os, glob
b = glob.glob("cases/scenario_wipe/acquisition/mediastore/**/external.db", recursive=True)[0]
d = tempfile.mkdtemp()
for s in ["", "-wal"]:
    if os.path.exists(b + s): shutil.copy(b + s, os.path.join(d, "e.db" + s))
c = sqlite3.connect(os.path.join(d, "e.db"))
names = ["Q4_Tender_Bids_FINAL.xlsx", "Client_Contacts_2026.xlsx", "apex_notes.txt", "Bid_Summary_K.pdf", "20261118_172200.jpg", "Screenshot_20261121_203300.png"]
print(f"{'wiped file':32} live row in MediaStore files table?")
for n in names:
    r = c.execute("select _id,_size,datetime(date_modified,'unixepoch','+5 hours') from files where _display_name=?", (n,)).fetchall()
    print(f"{n:32} {'YES ' + str(r) if r else 'no (only deleted remnants)'}")
c.close()
