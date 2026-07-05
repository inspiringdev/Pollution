"""
notify.py — sends SMS (Twilio) and email (SendGrid) notifications.

Both channels are hard-pointed at the single "to" address/number stored
in your own config — there is no code path that sends to anyone else.
Reads credentials from environment variables so secrets never sit in
config.json or get committed anywhere:

    TWILIO_ACCOUNT_SID
    TWILIO_AUTH_TOKEN
    TWILIO_FROM_NUMBER
    SENDGRID_API_KEY
    SENDGRID_FROM_EMAIL
"""

import os
from datetime import datetime


def _twilio_client():
    from twilio.rest import Client
    sid = os.environ.get("TWILIO_ACCOUNT_SID")
    token = os.environ.get("TWILIO_AUTH_TOKEN")
    if not sid or not token:
        raise RuntimeError("Set TWILIO_ACCOUNT_SID and TWILIO_AUTH_TOKEN env vars.")
    return Client(sid, token)


def send_sms(to_number, body):
    try:
        client = _twilio_client()
        from_number = os.environ.get("TWILIO_FROM_NUMBER")
        if not from_number:
            raise RuntimeError("Set TWILIO_FROM_NUMBER env var.")
        client.messages.create(to=to_number, from_=from_number, body=body)
        return True
    except Exception as e:
        print(f"[notify] SMS failed: {e}")
        return False


def send_email(to_email, subject, html_content):
    try:
        from sendgrid import SendGridAPIClient
        from sendgrid.helpers.mail import Mail

        api_key = os.environ.get("SENDGRID_API_KEY")
        from_email = os.environ.get("SENDGRID_FROM_EMAIL")
        if not api_key or not from_email:
            raise RuntimeError("Set SENDGRID_API_KEY and SENDGRID_FROM_EMAIL env vars.")

        message = Mail(
            from_email=from_email,
            to_emails=to_email,
            subject=subject,
            html_content=html_content,
        )
        sg = SendGridAPIClient(api_key)
        sg.send(message)
        return True
    except Exception as e:
        print(f"[notify] Email failed: {e}")
        return False


def notify_violation(user, violation_type, points, current_points, threshold, description=""):
    now = datetime.now().strftime("%d-%m-%Y %H:%M:%S")
    sms_body = (
        f"Eco Monitor: logged '{violation_type}' at {now}. "
        f"+{points} pts -> {current_points}/{threshold} this month."
    )
    send_sms(user["phone"], sms_body)

    html = f"""
    <h2>Eco Monitor — Violation Logged</h2>
    <p><b>Type:</b> {violation_type}</p>
    <p><b>Notes:</b> {description}</p>
    <p><b>Time:</b> {now}</p>
    <p><b>Points added:</b> {points}</p>
    <p><b>Current month total:</b> {current_points}/{threshold}</p>
    <p>This is a self-monitoring log you confirmed yourself.</p>
    """
    send_email(user["email"], "Eco Monitor: Violation Logged", html)


def notify_fine(user, fine_amount, month_summary):
    now = datetime.now().strftime("%d-%m-%Y %H:%M:%S")
    sms_body = (
        f"Eco Monitor: you reached your monthly point threshold. "
        f"Self-fine of {fine_amount} logged at {now}."
    )
    send_sms(user["phone"], sms_body)

    rows = "".join(
        f"<li>{v['timestamp']} — {v['violation_type']} (+{v['demerit_points']} pts)</li>"
        for v in month_summary
    )
    html = f"""
    <h2>Eco Monitor — Monthly Threshold Reached</h2>
    <p><b>Self-fine:</b> {fine_amount}</p>
    <p><b>Time:</b> {now}</p>
    <h3>This month's log:</h3>
    <ul>{rows}</ul>
    """
    send_email(user["email"], "Eco Monitor: Self-Fine Issued", html)


def notify_monthly_reset(user, previous_summary):
    html = f"""
    <h2>Eco Monitor — Monthly Reset</h2>
    <p>Previous month: {previous_summary['total_violations']} logged violations,
    {previous_summary['total_fines']} in self-fines.</p>
    <p>Points reset to 0 for the new month.</p>
    """
    send_email(user["email"], "Eco Monitor: Monthly Reset", html)
