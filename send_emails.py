#!/usr/bin/env python3
"""
Send personalized emails with attachments via Gmail.

Recipients are defined in a JSON file. Each entry can have its own subject,
body, and attachment. If an entry has no attachment, the default one passed
via --attachment is used.

Setup:
    1. Copy .env.example to .env and fill in GMAIL_USER / GMAIL_APP_PASSWORD.
    2. Enable 2-Step Verification on your Google Account and create an App Password:
       https://myaccount.google.com/apppasswords
    3. Install deps:  pip install -r requirements.txt
    4. Run:           python3 send_emails.py --help
"""

import argparse
import json
import os
import sys
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from email.mime.application import MIMEApplication
from email.utils import formatdate
import smtplib

try:
    from dotenv import load_dotenv
except ImportError:
    load_dotenv = None


# ---------------------------------------------------------------------------
# Configuration / environment
# ---------------------------------------------------------------------------

def load_env():
    """Load variables from .env if python-dotenv is available."""
    env_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), ".env")
    if load_dotenv is not None and os.path.isfile(env_path):
        load_dotenv(env_path)


def get_config():
    """Read configuration from environment with sensible defaults."""
    return {
        "sender": os.getenv("GMAIL_USER", ""),
        "password": os.getenv("GMAIL_APP_PASSWORD", ""),
        "smtp_host": os.getenv("SMTP_HOST", "smtp.gmail.com"),
        "smtp_port": int(os.getenv("SMTP_PORT", "587")),
    }


# ---------------------------------------------------------------------------
# Recipients (JSON)
# ---------------------------------------------------------------------------

def read_recipients(path):
    """Read recipients from a JSON file.

    Expected format: a list of objects, e.g.
    [
        {
            "email": "person1@example.com",
            "subject": "Candidature spontanée",
            "body": "Bonjour, je vous transmet ma candidature.",
            "attachment": "/path/to/specific.pdf"   # optional
        },
        {
            "email": "person2@example.com",
            "subject": "Another subject",
            "body": "Another body"
            # attachment omitted -> uses default from --attachment
        }
    ]
    """
    with open(path, "r", encoding="utf-8") as f:
        data = json.load(f)

    if not isinstance(data, list):
        raise ValueError("JSON file must contain a list of recipient objects.")

    recipients = []
    for idx, entry in enumerate(data):
        if not isinstance(entry, dict):
            raise ValueError(f"Entry {idx} is not an object.")
        email = entry.get("email", "").strip()
        if not email or "@" not in email:
            raise ValueError(f"Entry {idx} has no valid 'email'.")
        subject = entry.get("subject", "") or ""
        body = entry.get("body", "") or ""
        attachment = entry.get("attachment") or None
        recipients.append({
            "email": email,
            "subject": subject,
            "body": body,
            "attachment": attachment,
        })

    return recipients


# ---------------------------------------------------------------------------
# Message building
# ---------------------------------------------------------------------------

def build_message(sender, recipient_email, subject, body, attachment_path=None):
    """Build a MIME email message."""
    msg = MIMEMultipart()
    msg["From"] = sender
    msg["To"] = recipient_email
    msg["Subject"] = subject
    msg["Date"] = formatdate(localtime=True)

    msg.attach(MIMEText(body, "plain", "utf-8"))

    if attachment_path:
        if not os.path.isfile(attachment_path):
            raise FileNotFoundError(f"Attachment not found: {attachment_path}")

        with open(attachment_path, "rb") as f:
            part = MIMEApplication(
                f.read(),
                Name=os.path.basename(attachment_path),
            )
        part["Content-Disposition"] = (
            f'attachment; filename="{os.path.basename(attachment_path)}"'
        )
        msg.attach(part)

    return msg


# ---------------------------------------------------------------------------
# Sending
# ---------------------------------------------------------------------------

def send_emails(sender, password, recipients, default_attachment,
                smtp_host="smtp.gmail.com", smtp_port=587, dry_run=False):
    """Send personalized emails to all recipients via Gmail SMTP.

    Returns (sent_count, failed_list).
    """
    sent = 0
    failed = []

    # ---- Dry run: validate only, no network ----
    if dry_run:
        for r in recipients:
            try:
                att = r["attachment"] or default_attachment
                build_message(sender, r["email"], r["subject"], r["body"], att)
                print(f"[DRY RUN] Would send to: {r['email']}")
                if att:
                    print(f"           attachment: {att}")
                sent += 1
            except Exception as e:
                print(f"[DRY RUN] Failed to build message for {r['email']}: {e}")
                failed.append(r["email"])

        print("\n" + "=" * 50)
        print(f"Dry run complete. Would send: {sent}, Failed: {len(failed)}")
        if failed:
            print("Failed recipients:")
            for r in failed:
                print(f"  - {r}")
        return sent, failed

    # ---- Real send: connect to Gmail SMTP ----
    try:
        server = smtplib.SMTP(smtp_host, smtp_port)
        server.ehlo()
        server.starttls()
        server.ehlo()
        server.login(sender, password)
    except smtplib.SMTPAuthenticationError as e:
        print("ERROR: Gmail authentication failed.")
        print("       Use an App Password, not your regular Gmail password.")
        print("       Enable 2-Step Verification and create an App Password for Mail.")
        print(f"       Details: {e}")
        sys.exit(1)
    except Exception as e:
        print(f"ERROR: Could not connect to Gmail SMTP: {e}")
        sys.exit(1)

    try:
        for r in recipients:
            try:
                att = r["attachment"] or default_attachment
                msg = build_message(sender, r["email"], r["subject"], r["body"], att)
                server.sendmail(sender, r["email"], msg.as_string())
                print(f"Sent to: {r['email']}")
                if att:
                    print(f"           attachment: {att}")
                sent += 1
            except Exception as e:
                print(f"Failed to send to {r['email']}: {e}")
                failed.append(r["email"])
    finally:
        server.quit()

    print("\n" + "=" * 50)
    print(f"Done. Sent: {sent}, Failed: {len(failed)}")
    if failed:
        print("Failed recipients:")
        for r in failed:
            print(f"  - {r}")

    return sent, failed


# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------

def parse_args():
    parser = argparse.ArgumentParser(
        description="Send personalized emails with attachments via Gmail."
    )
    parser.add_argument(
        "recipients_file",
        help="JSON file with recipient list (each entry: email, subject, body, attachment).",
    )
    parser.add_argument(
        "--attachment", default=None,
        help="Default attachment path used when a recipient has no attachment.",
    )
    parser.add_argument(
        "--sender", help="Your Gmail address (defaults to GMAIL_USER from .env)."
    )
    parser.add_argument(
        "--password", help="Your Gmail App Password (defaults to GMAIL_APP_PASSWORD from .env)."
    )
    parser.add_argument(
        "--dry-run", action="store_true",
        help="Validate and show what would be sent without actually sending."
    )
    return parser.parse_args()


def main():
    load_env()
    config = get_config()
    args = parse_args()

    # Recipients (JSON)
    if not os.path.isfile(args.recipients_file):
        print(f"ERROR: Recipients file not found: {args.recipients_file}")
        sys.exit(1)

    try:
        recipients = read_recipients(args.recipients_file)
    except (json.JSONDecodeError, ValueError) as e:
        print(f"ERROR: Invalid recipients file: {e}")
        sys.exit(1)

    if not recipients:
        print("ERROR: No valid recipients found.")
        sys.exit(1)
    print(f"Loaded {len(recipients)} recipient(s).")

    # Credentials: CLI args override .env
    sender = args.sender or config["sender"]
    password = args.password or config["password"]

    if not sender:
        print("ERROR: No sender email set. Use --sender or set GMAIL_USER in .env.")
        sys.exit(1)
    if not password and not args.dry_run:
        import getpass
        password = getpass.getpass(f"Enter App Password for {sender}: ")

    send_emails(
        sender=sender,
        password=password or "",
        recipients=recipients,
        default_attachment=args.attachment,
        smtp_host=config["smtp_host"],
        smtp_port=config["smtp_port"],
        dry_run=args.dry_run,
    )


if __name__ == "__main__":
    main()