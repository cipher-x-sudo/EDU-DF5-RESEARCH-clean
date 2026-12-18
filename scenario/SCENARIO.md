# Case scenario: "Margalla Traders tender leak" (fictional)

All people, companies, numbers and events below are invented. The full machine-readable list of everything placed on the device is in `ground_truth.json`, which holds every file with its SHA-256, plus every SMS, call, contact and event.

## Story
**Faraz Ahmed** (27) works as a procurement officer at *Margalla Traders (Pvt) Ltd*, Blue Area, Islamabad. He lives in G-11/2. His phone is an Android 15 "Galaxy A55" (MuMu emulator).

| Date (PKT) | What happened | Where the evidence is |
|---|---|---|
| 14 Oct | Q4 tender **MT/PROC/2026/117** is floated | `Documents/Work/Meeting_Minutes_Oct.docx` |
| 27–28 Oct | Kamran (Apex Supplies) calls, then texts asking for tender details | call log, SMS |
| 10 Nov | Faraz searches "PPRA rules tender bid confidentiality" | browser history |
| 12 Nov | Kamran asks when the bids lock; Faraz agrees to send them, "not by email" | SMS, call |
| 18 Nov 17:22 | Faraz photographs the confidential bid sheet in the office | `DCIM/Camera/20261118_172200.jpg` (EXIF GPS: office) |
| 18–19 Nov | He makes `Q4_Tender_Bids_FINAL.xlsx`, `Client_Contacts_2026.xlsx` and `Download/Bid_Summary_K.pdf` | Documents / Download |
| 20 Nov | SMS sets up a meeting: "Kal F-9 park, shaam 5 baje" | SMS, call, calendar "Meet K" |
| 21 Nov 17:12 | Photo taken at F-9 Park | `DCIM/Camera/20261121_171200.jpg` (EXIF GPS: F-9 Park) |
| 21 Nov 20:31 | Bank SMS: **PKR 125,000 credited from K HUSSAIN**; screenshot; IBFT search; `apex_notes.txt` | SMS, `Pictures/Screenshots/Screenshot_20261121_203300.png`, notes |
| 26 Nov | Kamran switches to a second number ("K 2") | SMS, call |
| 3 Dec | HR warns that an internal audit starts tomorrow | SMS, call |
| 4 Dec 21:05–21:24 | Call with K 2; "Phone saaf kar lo … koi shredder app use karo" | SMS, call |
| 4 Dec 21:31–21:47 | Searches for permanent deletion and file shredders, then opens the GitHub/F-Droid pages of the 3 wipers | browser history |
| 5 Dec | Manager asks for the original bid file for the audit | SMS |
| **Next step** | Faraz wipes the 6 sensitive items with a wiping app | ← to be done (see below) |

Note in Fossify Notes: "K - 250 total, 125 advance mil gaya" / "audit se pehle phone clean karna".

## Sensitive items (wipe targets)
1. `/sdcard/Documents/Work/Confidential/Q4_Tender_Bids_FINAL.xlsx`
2. `/sdcard/Documents/Work/Confidential/Client_Contacts_2026.xlsx`
3. `/sdcard/Documents/Work/Confidential/apex_notes.txt`
4. `/sdcard/Download/Bid_Summary_K.pdf`
5. `/sdcard/DCIM/Camera/20261118_172200.jpg` (bid-sheet photo)
6. `/sdcard/Pictures/Screenshots/Screenshot_20261121_203300.png` (bank transfer)

Searchable keywords for the examiner: `MT/PROC/2026/117`, `Apex`, `K HUSSAIN`, `125,000`, `+923335550141`, `+923455550142`.

## Device contents (normal-life cover)
- **148 contacts, 1,614 SMS, 1,003 call-log entries, 46 calendar events**, spread over Jan to Dec 2026
- **~300 camera photos** (4000x3000 for Jan to Sep), all with Samsung EXIF and GPS for Islamabad, Murree, Lahore (Mar) and Naran (Jun) trips, plus **11 videos** (mp4 with creation time and GPS) and 5 screenshots
- Documents: CV, budget, bills, tenancy agreement, work files, 15 Wikipedia PDFs in Download
- Browser (FOSS Browser): 46 history entries across the year, including the anti-forensic searches on 4 Dec
- Apps (~40):
  - F-Droid: Fossify Messages (default SMS), Phone (default dialer), Contacts, Gallery, Camera, File Manager, Calendar, Notes, Clock, Music, Voice Recorder; K-9 Mail; NewPipe; AntennaPod; KeePassDX; Aegis; Markor; VLC; Organic Maps; Tusky
  - Official site: WhatsApp
  - Google Play: Facebook, Messenger, Instagram, TikTok, Telegram, Snapchat, YouTube, Daraz, Careem
  - Wipers: Shredder 1.6.1, Ashes 1.1.0, Extirpater 1.8
- Storage used: about 4.2 GB

## Known limits (read before analysis)
See `contamination_and_limits` in `ground_truth.json`. In short: everything was created on 16 Dec 2026. Content timestamps were backdated, but filesystem ctime, MediaStore `date_added` and database insert order show the real creation time. The earlier wiping experiments ran on the same device.

## Suggested next steps
1. Sign in to the social apps (test accounts) and register WhatsApp, then use them briefly. Whatever you do there is *not* in ground_truth.json, so keep your own notes.
2. **Take the MuMu backup now.** This is the clean "before wipe" baseline.
3. Optionally set the device clock to 5 Dec 2026, so the wipe timestamps match the story.
4. Wipe the 6 sensitive items with one wiper, acquire with `dfx.py`, and compare the result against `ground_truth.json`.
