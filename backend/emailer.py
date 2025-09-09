import smtplib
from email.mime.text import MIMEText
from .config import settings


def send_email(to_email: str, subject: str, body: str):
    if not all([settings.SMTP_HOST, settings.SMTP_USER, settings.SMTP_PASS, settings.SMTP_FROM]):
        return False
    
    # Type assertions after null check - we know these are not None here
    smtp_host = settings.SMTP_HOST
    smtp_user = settings.SMTP_USER
    smtp_pass = settings.SMTP_PASS
    smtp_from = settings.SMTP_FROM
    
    if not smtp_host or not smtp_user or not smtp_pass or not smtp_from:
        return False
    
    msg = MIMEText(body)
    msg["Subject"] = subject
    msg["From"] = smtp_from
    msg["To"] = to_email
    
    with smtplib.SMTP(smtp_host, settings.SMTP_PORT) as server:
        server.starttls()
        server.login(smtp_user, smtp_pass)
        server.send_message(msg)
    return True