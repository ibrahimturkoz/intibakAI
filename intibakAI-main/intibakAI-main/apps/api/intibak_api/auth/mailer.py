from dataclasses import dataclass
from typing import Protocol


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
