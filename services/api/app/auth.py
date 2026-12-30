from fastapi import Request
from google.auth.transport.requests import Request as GoogleRequest
from google.oauth2 import id_token

from .core import Settings


def authorize(r: Request, s: Settings) -> bool:
    if not s.hosted:
        return bool(
            r.client
            and r.client.host in ("127.0.0.1", "::1")
            and r.url.hostname in ("127.0.0.1", "localhost", "::1")
        )
    e = s.env
    try:
        if s.role == "api":
            claims = id_token.verify_token(
                r.headers["x-goog-iap-jwt-assertion"],
                GoogleRequest(),
                audience=e["IAP_AUDIENCE"],
                certs_url="https://www.gstatic.com/iap/verify/public_key",
            )
            return (
                claims["iss"] == "https://cloud.google.com/iap"
                and claims["sub"] == e["OWNER_SUB"]
                and claims["email"].casefold() == e["OWNER_EMAIL"].casefold()
            )
        if not r.headers["authorization"].startswith("Bearer "):
            return False
        token = r.headers["authorization"].removeprefix("Bearer ")
        claims = id_token.verify_oauth2_token(token, GoogleRequest(), audience=e["SERVICE_AUD"])
        return claims["sub"] == e["SERVICE_SUB"] and claims["email_verified"] is True
    except Exception:
        return False
