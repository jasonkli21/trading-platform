"""Independent scripted IEX peers and local M4 consumer."""

from dataclasses import replace
from datetime import timedelta
from threading import Thread

from websockets.sync.server import serve

from ..core import encode, iso
from ..stream.delivery import drain
from ..stream.fixtures import OPEN, clock, frame, wire
from ..stream.journal import Collector, control, transaction
from ..stream.policy import Policy
from ..stream.recovery import recover
from ..stream.verify import verify
from ..stream.wire import MIN, load
from .alpaca import PATH, WS, History, Subscription
from .peer import Peer
from .policy import Denied, need


class Tape(Peer):
    def __init__(self, frames, prices, fail="", symbols=None):
        self.frames = frames
        self.prices = prices
        self.fail = fail
        self.symbols = symbols or ["FABX"]
        self.subscriptions = 0
        super().__init__(self.page)

    def page(self, path, q, h):
        need(
            path == PATH
            and q["feed"] == "iex"
            and q["asof"] == "2026-08-04"
            and q["adjustment"] == "raw"
            and q["symbols"] == "FABX"
        )
        need(
            all(
                h[k.replace("_", "-")] == self.credentials[k]
                for k in ("APCA_API_KEY_ID", "APCA_API_SECRET_KEY")
            )
        )
        second = q.get("page_token") == "more"
        if second and self.fail == "denied":
            return 403, {}, {}
        rows = [
            {k: v for k, v in wire(i, price).items() if k not in ("S", "T")}
            for i, price in enumerate(self.prices)
        ]
        if self.fail == "missing":
            rows.pop()
        if second and self.fail == "conflict":
            rows[3]["c"] = rows[3]["l"] = 99
        page: dict = dict(
            bars={"FABX": rows[3:] if second else rows[:4]},
            next_page_token=None if second and self.fail != "loop" else "more",
        )
        if self.fail == "empty":
            page["confirmed_empty"] = []
        if self.fail == "feed":
            page["feed"] = "sip"
        return 200, page, {}

    def socket(self, ws):
        need(ws.request.path == WS)
        ws.send(encode([dict(T="success", msg="connected")]))
        need(
            load(ws.recv(timeout=4, decode=False))
            == dict(action="auth", key="FAKEkey", secret="FAKEsecret")
        )
        ws.send(encode([dict(T="success", msg="authenticated")]))
        sub = dict(bars=self.symbols, updatedBars=self.symbols)
        need(load(ws.recv(timeout=4, decode=False)) == dict(action="subscribe", **sub))
        self.subscriptions += 1
        if self.fail == "ack":
            sub["bars"] = ["OTHER"]
        ws.send(encode([dict(T="subscription", **sub)]))
        for raw in self.frames:
            ws.send(raw.decode())

    def __enter__(self):
        self.server = serve(self.socket, "127.0.0.1", 0, compression=None, close_timeout=1)
        self.port = self.server.socket.getsockname()[1]
        Thread(target=self.server.serve_forever, daemon=True).start()
        return super().__enter__()

    def __exit__(self, *args):
        self.server.shutdown()
        super().__exit__(*args)


def stream(engine, s, gap=False, fail=""):
    local = replace(s, role="stream-demo")
    c = Collector(engine, local)
    frames = [frame(wire(i)) for i in range(6)]
    if not gap:
        frames.extend([frame(wire(6, 98)), frame(wire(6, 98)), frame(wire(6, 99.5, kind="u"))])
    prices = [100] * 6 + [98 if gap else 99.5, 100, 100]
    # Separate expected final values. Never construct this from the HTTP response.
    truth = {iso(OPEN + i * MIN): ("98" if gap else "99.5") if i == 6 else "100" for i in range(9)}
    with Tape(frames, prices, fail) as peer:
        ws = Subscription(engine, s, peer)
        with ws.open(["FABX"], c, OPEN, Policy(quiet=False, channel="capture")) as receive:
            for i in range(len(frames)):
                receive(clock(min(i, 6)) + timedelta(seconds=10 * max(i - 6, 0)))
                drain(engine, local)
            try:
                receive(clock(7))
            except Denied as exc:
                need(str(exc) == "Disconnected")
        drain(engine, local)
        peer.frames = [frame(wire(8))]
        with ws.open(["FABX"], c, clock(8)) as receive:
            receive(clock(8))
            drain(engine, local)
            recover(c, "FABX", clock(8), None, truth, adapter=History(engine, s, peer))
            drain(engine, local)
            need(peer.subscriptions == 2)
            with transaction(engine, local, False) as db:
                verify(db)
                state = control(db)["state"]["series"]["FABX"]
                accepted = db.all(
                    "select id from stream_intent where status='accepted' order by id"
                )
                need(len(accepted) == (0 if gap else 2), "Unexpected effects")
                summary = dict(
                    accepted=accepted,
                    status=state["status"],
                    reason=state["reason"],
                    duplicates=state["duplicates"],
                    recoveries=state["recoveries"],
                )
            # The finite simulation ends here. Don't advertise active coverage afterwards.
            c.drop(clock(8))
            drain(engine, local)
            return summary
