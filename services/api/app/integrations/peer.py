"""Ephemeral loopback only. No configurable host, URL, credentials or proxy."""

from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from threading import Thread
from urllib.parse import parse_qs, urlsplit
from uuid import uuid4

from ..core import encode


class Peer:
    credentials = dict(
        SEC_ID="Synthetic owner@example.invalid",
        TIINGO_TOKEN="FAKEtiingo",
        FRED_API_KEY="FAKEfred",
        APCA_API_KEY_ID="FAKEkey",
        APCA_API_SECRET_KEY="FAKEsecret",
    )

    def __init__(self, respond):
        self.identity = str(uuid4())
        self.calls: list[str] = []

        class Handler(BaseHTTPRequestHandler):
            def log_message(self, *args):
                pass

            def do_GET(handler):
                url = urlsplit(handler.path)
                q = {k: v[0] for k, v in parse_qs(url.query).items()}
                self.calls.append(url.path)
                try:
                    status, body, headers = respond(url.path, q, handler.headers)
                except Exception:
                    status, body, headers = 400, {}, {}
                raw = body if isinstance(body, bytes) else encode(body).encode()
                handler.send_response(status)
                handler.send_header("Content-Length", str(len(raw)))
                for k, v in headers.items():
                    handler.send_header(k, str(v))
                handler.end_headers()
                handler.wfile.write(raw)

        self.http = ThreadingHTTPServer(("127.0.0.1", 0), Handler)

    def __enter__(self):
        Thread(target=self.http.serve_forever, args=(0.02,), daemon=True).start()
        return self

    def __exit__(self, *args):
        self.http.shutdown()
        self.http.server_close()
