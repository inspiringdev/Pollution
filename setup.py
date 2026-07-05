"""
setup.py — run this once before main.py.

Registers your name/phone/email and trains the local face-match model
(so the system can tell "you" apart from anyone else who wanders past
the webcam — it does not store or track anyone else's face at all).
"""

import database as db
from detection import FaceGate, capture_face_samples


def run():
    print("==========================================")
    print("  ECO MONITOR - PERSONAL SETUP")
    print("==========================================")
    print("This tracks only you. All data stays in a local")
    print("SQLite file (eco_monitor.db) on this machine.\n")

    name = input("Your name: ").strip()
    phone = input("Your phone number, with country code (e.g. +9230XXXXXXXX): ").strip()
    email = input("Your email address: ").strip()

    print("\nNow let's capture your face so the system can recognize you.")
    samples = capture_face_samples(num_samples=25)

    if len(samples) < 10:
        print(f"\nOnly captured {len(samples)} samples — recommend at least 10-15 for reliability.")
        proceed = input("Continue anyway? (y/n): ").strip().lower()
        if proceed != "y":
            print("Setup cancelled. Run setup.py again when ready.")
            return

    gate = FaceGate()
    gate.train(samples)

    db.init_db()
    db.save_user(name, phone, email, str(gate.trained))

    print("\n==========================================")
    print("  SETUP COMPLETE")
    print("==========================================")
    print(f" Name: {name}")
    print(f" Phone: {phone}")
    print(f" Email: {email}")
    print(f" Face samples trained: {len(samples)}")
    print("\nBefore running main.py, set these environment variables")
    print("for SMS/email to work (see README.md):")
    print("  TWILIO_ACCOUNT_SID, TWILIO_AUTH_TOKEN, TWILIO_FROM_NUMBER")
    print("  SENDGRID_API_KEY, SENDGRID_FROM_EMAIL")
    print("\nRun `python main.py` to start monitoring.")


if __name__ == "__main__":
    run()
