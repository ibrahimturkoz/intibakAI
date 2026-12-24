import smtplib
import ssl
from dataclasses import dataclass
from email.message import EmailMessage
from typing import Literal, Protocol

from intibak_api.config import Settings


@dataclass(frozen=True)
class OutgoingEmail:
    to: str
    subject: str
    body: str


class Mailer(Protocol):
    def send(self, to: str, subject: str, body: str) -> None: ...


class OutboxMailer:
    """In-memory outbox for development and tests. Bodies hold one-time tokens: never log them."""

    def __init__(self) -> None:
        self.sent: list[OutgoingEmail] = []

    def send(self, to: str, subject: str, body: str) -> None:
        self.sent.append(OutgoingEmail(to=to, subject=subject, body=body))


class SmtpMailer:
    """Always encrypts the connection (STARTTLS or implicit TLS) and verifies the certificate."""

    def __init__(
        self,
        host: str,
        port: int,
        sender: str,
        *,
        username: str = "",
        password: str = "",
        security: Literal["starttls", "ssl"] = "starttls",
        timeout: float = 10.0,
    ) -> None:
        self._host = host
        self._port = port
        self._sender = sender
        self._username = username
        self._password = password
        self._security = security
        self._timeout = timeout

    def send(self, to: str, subject: str, body: str) -> None:
        message = EmailMessage()
        message["From"] = self._sender
        message["To"] = to
        message["Subject"] = subject
        message.set_content(body)
        context = ssl.create_default_context()
        smtp: smtplib.SMTP
        if self._security == "ssl":
            smtp = smtplib.SMTP_SSL(self._host, self._port, timeout=self._timeout, context=context)
        else:
            smtp = smtplib.SMTP(self._host, self._port, timeout=self._timeout)
        with smtp:
            if self._security == "starttls":
                smtp.starttls(context=context)
            if self._username:
                smtp.login(self._username, self._password)
            smtp.send_message(message)


def create_mailer(settings: Settings) -> Mailer:
    if settings.mail_backend == "outbox":
        if settings.app_env == "production":
            raise ValueError("MAIL_BACKEND=outbox is not allowed in production")
        return OutboxMailer()
    if not settings.smtp_host or not settings.smtp_from:
        raise ValueError("SMTP_HOST and SMTP_FROM are required when MAIL_BACKEND=smtp")
    return SmtpMailer(
        settings.smtp_host,
        settings.smtp_port,
        settings.smtp_from,
        username=settings.smtp_username,
        password=settings.smtp_password,
        security=settings.smtp_security,
    )
