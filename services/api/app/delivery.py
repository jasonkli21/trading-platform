from typing import Protocol

import httpx

from .config import enqueue, prefs
from .core import DB, Row, Settings, digest


def recipient(s: Settings):
    return digest(s.env["OWNER_EMAIL"].casefold()) if s.hosted else "capture"


def queue_mail(db: DB, at, key, destination="capture"):
    db.run(
        """insert into delivery values(:key,:at,'queued',:dest) on conflict do nothing""",
        key=key,
        at=at,
        dest=destination,
    )
    enqueue(db, "mail", "mail:" + key, at, {"key": key}, priority=3)


def notify(db: DB, at, key, message, ref=None, *, eligible_at=None):
    added = db.run(
        "insert into inbox values(:k,:at,:m,:r) on conflict do nothing",
        k=key,
        at=at,
        m=message,
        r=ref,
    )
    if not added.rowcount:
        return
    current = prefs(db, at)
    if not current["spec"]["email"]:
        return
    if eligible_at:
        then = prefs(db, db.visible_through(eligible_at))
        if not then["spec"]["email"] or then.get("recipient") != current.get("recipient"):
            return
    queue_mail(db, at, key, current.get("recipient") or "capture")


class Mail(Protocol):
    def send(self, key: str) -> tuple[str, Row | None]: ...


def content(origin):
    return {
        "subject": "Private research update",
        "text": "Open your private inbox at " + origin + "/",
    }


class Capture:
    def send(self, key):
        return "captured", content("http://127.0.0.1:8000")


class Resend:
    def __init__(self, settings):
        self.env = settings.env
        self.destination = recipient(settings)

    def send(self, key):
        # A timeout or server error may follow acceptance. Never blindly retry it.
        try:
            response = httpx.post(
                "https://api.resend.com/emails",
                headers={
                    "Authorization": "Bearer " + self.env["MAIL_KEY"],
                    "Idempotency-Key": digest(key),
                },
                json={
                    **content(self.env["ORIGIN"]),
                    "from": self.env["MAIL_FROM"],
                    "to": [self.env["OWNER_EMAIL"]],
                },
                timeout=8,
                trust_env=False,
            )
        except (httpx.ConnectTimeout, httpx.ConnectError):
            return "retry", None
        except httpx.HTTPError:
            return "uncertain", None
        if response.status_code == 429:
            return "retry", None
        if response.is_success:
            return "accepted", None
        return ("failed" if response.status_code in (400, 401, 403, 422) else "uncertain"), None


def mailer(s: Settings) -> Mail:
    return (
        Resend(s)
        if s.hosted and s.mode == "connected" and s.role == "worker" and s.env.get("MAIL_KEY")
        else Capture()
    )
