"""Sends e-mails to students (for example: "the security office found your item").

If the MAIL_SERVER environment variable is set, the e-mail is really sent with SMTP.
The login details come only from environment variables, never from the code:
    MAIL_SERVER, MAIL_PORT (default 587), MAIL_USERNAME, MAIL_PASSWORD, MAIL_FROM
If MAIL_SERVER is not set (demo mode), the e-mail is printed in the terminal instead.
Every e-mail is also kept in app.extensions["outbox"] so tests can check it.
"""
import os
import smtplib
from email.message import EmailMessage

from flask import current_app


def send_mail(to, subject, body):
    current_app.extensions.setdefault("outbox", []).append({"to": to, "subject": subject, "body": body})

    server = os.environ.get("MAIL_SERVER")
    if not server or current_app.config.get("TESTING"):
        print(f"\n--- E-mail (demo mode, not really sent) ---\nTo: {to}\nSubject: {subject}\n\n{body}\n---\n", flush=True)
        return False

    msg = EmailMessage()
    msg["From"] = os.environ.get("MAIL_FROM") or os.environ.get("MAIL_USERNAME", "")
    msg["To"] = to
    msg["Subject"] = subject
    msg.set_content(body)
    try:
        with smtplib.SMTP(server, int(os.environ.get("MAIL_PORT", "587")), timeout=10) as smtp:
            smtp.starttls()
            if os.environ.get("MAIL_USERNAME"):
                smtp.login(os.environ["MAIL_USERNAME"], os.environ.get("MAIL_PASSWORD", ""))
            smtp.send_message(msg)
        return True
    except (OSError, smtplib.SMTPException) as e:
        current_app.logger.warning("E-mail to %s could not be sent: %s", to, e)
        return False
