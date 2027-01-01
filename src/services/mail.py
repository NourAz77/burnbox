import smtplib
from email.message import EmailMessage

from config import MAIL_FROM, SMTP_HOST, SMTP_PORT
from errors import MailFailed


def send_mail(to: str, subject: str, body: str) -> None:
    message = EmailMessage()
    message["From"] = MAIL_FROM
    message["To"] = to
    message["Subject"] = subject
    message.set_content(body)
    try:
        with smtplib.SMTP(SMTP_HOST, SMTP_PORT, timeout=10) as smtp:
            smtp.send_message(message)
    except OSError as err:
        raise MailFailed from err
