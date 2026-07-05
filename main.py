"""
main.py — run the live session.

Flow each frame:
  1. Check whether the person in view is you (FaceGate). If not, the
     frame is skipped entirely — nothing is logged, nothing is stored.
  2. If it's you, run the object flagger. If it sees something like a
     bottle/cup/food item, it shows an on-screen prompt.
  3. YOU decide: press a number key to log it under a specific category,
     or ignore it. Nothing is ever logged automatically without your
     keypress confirmation.

Keys while running:
  1-7   log the flagged/current moment under that offense category
  s     open a quick manual-log menu (works even with nothing flagged)
  q     quit and show a session summary
"""

import time
import cv2

import database as db
import notify
import dashboard
from offense_config import OFFENSE_CATEGORIES, PENALTY_THRESHOLD_POINTS, FINE_AMOUNT
from detection import FaceGate, ObjectFlagger

CATEGORY_KEYS = {str(i + 1): key for i, key in enumerate(OFFENSE_CATEGORIES.keys())}


def print_category_legend():
    print("\nCategories (press number key to log):")
    for k, key in CATEGORY_KEYS.items():
        info = OFFENSE_CATEGORIES[key]
        print(f"  [{k}] {key} (+{info['demerit_points']} pts) - {info['description']}")
    print("  [s] manual log menu   [q] quit\n")


def log_and_notify(user, category):
    info = OFFENSE_CATEGORIES[category]
    result = db.log_violation(
        category,
        info["demerit_points"],
        penalty_threshold=PENALTY_THRESHOLD_POINTS,
        fine_amount=FINE_AMOUNT,
    )
    print(f"Logged: {category} (+{info['demerit_points']} pts) "
          f"-> {result['current_points']}/{PENALTY_THRESHOLD_POINTS} this month")

    notify.notify_violation(
        user, category, info["demerit_points"], result["current_points"],
        PENALTY_THRESHOLD_POINTS, info["description"],
    )

    if result["fine_issued"]:
        print(f"THRESHOLD REACHED — self-fine of {result['fine_amount']} logged.")
        month_rows = db.get_month_violations()
        notify.notify_fine(user, result["fine_amount"], month_rows)


def manual_menu(user):
    print_category_legend()
    choice = input("Category number (or blank to cancel): ").strip()
    if choice in CATEGORY_KEYS:
        log_and_notify(user, CATEGORY_KEYS[choice])
    else:
        print("Cancelled.")


def main():
    db.init_db()
    user = db.get_user()
    if not user:
        print("No user registered yet. Run `python setup.py` first.")
        return

    gate = FaceGate()
    if not gate.trained:
        print("Face model not found/trained. Run `python setup.py` first.")
        return

    flagger = ObjectFlagger()

    print("==========================================")
    print("  ECO MONITOR - RUNNING")
    print("==========================================")
    print(f" Tracking: {user['name']}")
    print(" Press 'q' at any time to quit.\n")
    print_category_legend()

    cap = cv2.VideoCapture(0)
    last_flag_time = 0
    flag_cooldown_sec = 4  # avoid re-flagging the same object every frame

    session_start_count = db.get_status()["total_violations"]

    while True:
        ret, frame = cap.read()
        if not ret:
            print("Webcam not available.")
            break

        gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
        display = frame.copy()
        you_present = gate.is_you(gray)

        status_text = "YOU detected" if you_present else "no match / not you"
        color = (0, 200, 0) if you_present else (0, 0, 200)
        cv2.putText(display, status_text, (10, 30), cv2.FONT_HERSHEY_SIMPLEX, 0.7, color, 2)

        flagged_now = []
        if you_present and (time.time() - last_flag_time) > flag_cooldown_sec:
            flags = flagger.flag(frame)
            if flags:
                flagged_now = flags
                last_flag_time = time.time()

        for label, conf, box in flagged_now:
            x1, y1, x2, y2 = [int(v) for v in box]
            cv2.rectangle(display, (x1, y1), (x2, y2), (0, 165, 255), 2)
            cv2.putText(display, f"{label} {conf:.2f}", (x1, max(20, y1 - 8)),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 165, 255), 2)

        if flagged_now:
            labels = ", ".join(sorted(set(f[0] for f in flagged_now)))
            print(f"\n[flagged] Possible item(s) in view: {labels}")
            print_category_legend()

        cv2.imshow("Eco Monitor - Personal (press q to quit, s for manual log)", display)

        key = cv2.waitKey(1) & 0xFF
        if key == ord('q'):
            break
        elif key == ord('s'):
            manual_menu(user)
        else:
            k = chr(key) if key != 255 else ""
            if k in CATEGORY_KEYS:
                log_and_notify(user, CATEGORY_KEYS[k])

    cap.release()
    cv2.destroyAllWindows()

    new_count = db.get_status()["total_violations"]
    print("\n=========== SESSION SUMMARY ===========")
    print(f" Violations logged this session: {new_count - session_start_count}")
    dashboard.print_status()


if __name__ == "__main__":
    main()
