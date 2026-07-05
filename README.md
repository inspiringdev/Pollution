# Eco Monitor — Personal Environmental Self-Tracker

A local, single-user tool that helps **you** keep track of your own small
environmental habits (littering, wasted food/water/energy, etc.), using
your webcam only to (a) confirm it's you in frame and (b) flag candidate
moments — like a bottle or food item in view — for you to log yourself.

**What this is not:** it is not a surveillance tool, it does not identify
or track anyone else, it makes no automatic decisions about "guilt," and
it does not send data anywhere except the SMS/email you configure for
yourself.

## How it works

1. `setup.py` — one-time: enter your name/phone/email, then take ~25
   webcam selfies. These train a local face-match model so the app can
   tell "you" from anyone else who happens to walk into frame (that
   person's data is never stored — the frame is simply ignored).
2. `main.py` — the live session:
   - Every frame checks "is this you?" If not, nothing happens.
   - A general object detector (YOLOv8n) looks for things like bottles,
     cups, or food items and puts a box around them — this is just a
     *prompt* to pay attention, not a verdict. It cannot actually tell
     whether you littered.
   - **You** press a number key to log a real violation under a
     category (littering, food waste, water waste, etc.), or press `s`
     for a manual menu, or ignore the flag entirely.
   - Logged violations add demerit points. At 10 points in a month, a
     self-fine (default ₹/whatever-currency 100) is recorded and you get
     notified — this is just a log entry, not an actual payment.
3. `dashboard.py` — prints your current month's status any time via:
   ```
   python -c "import dashboard; dashboard.print_status(); dashboard.print_recent()"
   ```

## Setup

```bash
python -m venv venv
source venv/bin/activate        # Windows: venv\Scripts\activate
pip install -r requirements.txt
```

The first run of `main.py` will auto-download the small YOLOv8n weights
file (~6MB) via `ultralytics`. If that download fails (no internet, or
your network blocks it), the object-flagging feature is simply disabled
and printed as a warning — manual logging (`s` menu) still works fully.

### Notifications (optional but requested)

Set these as environment variables before running (don't hardcode them
in any file you might share or commit):

```bash
export TWILIO_ACCOUNT_SID="..."
export TWILIO_AUTH_TOKEN="..."
export TWILIO_FROM_NUMBER="+1..."      # a Twilio number you own
export SENDGRID_API_KEY="..."
export SENDGRID_FROM_EMAIL="you@yourdomain.com"  # a verified sender in SendGrid
```

If these aren't set, `main.py` still works — it will print
`[notify] SMS failed: ...` / `[notify] Email failed: ...` to the
console and keep going; nothing crashes.

### Run

```bash
python setup.py    # once
python main.py      # each session
```

## Customizing categories/points

Edit `offense_config.py`:
- `OFFENSE_CATEGORIES` — add/remove/reword categories and point values
- `PENALTY_THRESHOLD_POINTS` / `FINE_AMOUNT` — when a self-fine triggers
- `FLAGGED_OBJECT_CLASSES` — which COCO object labels prompt a flag

## Data & privacy notes

- Everything lives in `eco_monitor.db` (SQLite) and `face_model/` in this
  folder. Nothing is uploaded anywhere.
- The face model only distinguishes "the one registered person" from
  "not that person" — it doesn't identify who anyone else is, and no
  image of anyone else is ever saved.
- Delete `eco_monitor.db` and `face_model/` any time to wipe all data
  and start over.
