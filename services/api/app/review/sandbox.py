"""Dedicated CLI-only fictional exchange journal. The web application can only read differences."""

from decimal import Decimal as D

from ..core import DB, clean, digest, encode
from ..paper.journal import local_only, require
from .history import now

ORIGIN = "https://paper-api.alpaca.markets"
ACCOUNT = "fictional-paper"
RUNNER = "local-sandbox"
SESSION = "partial-1"


class Exchange:
    """Local protocol double. Losing the first ack does not erase acceptance."""

    def __init__(self):
        self.orders: dict = {}
        self.calls: list = []
        self.profile = dict(id=ACCOUNT, paper=True, live=False)

    def __call__(self, method, url, body):
        self.calls.append((method, url))
        if url == ORIGIN + "/v2/account":
            return 200, self.profile
        if method == "POST":
            self.orders[body["client_order_id"]] = dict(body, status="accepted", account=ACCOUNT)
            raise TimeoutError
        order = self.orders.get(body["client_order_id"])
        return (200, order) if order else (404, {})


def call(exchange, method, path, body, origin=ORIGIN):
    require(
        origin == ORIGIN
        and type(exchange) is Exchange
        and (method, path)
        in {
            ("GET", "/v2/account"),
            ("POST", "/v2/orders"),
            ("GET", "/v2/orders:by_client_order_id"),
        },
        "Unverified sandbox",
    )
    if path != "/v2/account":
        call(exchange, "GET", "/v2/account", {})
    status, result = exchange(method, origin + path, body)
    require(status == 200, "Uncertain paper response")
    if path == "/v2/account":
        require(
            type(result) is dict
            and result == dict(id=ACCOUNT, paper=True, live=False)
            and result["paper"] is True
            and result["live"] is False,
            "Unproved paper account",
        )
    else:
        require(
            result["account"] == ACCOUNT and result["client_order_id"] == body["client_order_id"],
            "Wrong paper identity",
        )
    return result


def history(db, session):
    local_only(db)
    data = []
    for i, row in enumerate(
        db.all("select * from sandbox_event where session=:s order by seq", s=session), 1
    ):
        require(
            row["seq"] == i
            and row["digest"] == digest([session, i, row["identity"], row["at"], row["body"]]),
            "Sandbox journal changed",
        )
        data.append(row["body"])
    return data


def reconcile(data):
    cash = D(1000)
    qty = D(0)
    size = D(0)
    cancelled = D(0)
    state = "empty"
    diffs = []
    seen: dict = {}
    intent = None
    for event in data:
        kind = event["kind"]
        if kind == "intent":
            require(not intent and event["manual"] is True, "Manual intent required")
            intent = event["request"]
            size = D(intent["qty"])
            require(
                size > 0 and intent["side"] == "buy" and intent["symbol"] == "FABX",
                "Invalid sandbox order",
            )
            state = "intent"
        elif kind == "dispatch":
            require(state == "intent", "Lookup required")
            state = "uncertain"
        elif kind in ("accepted", "rejected", "timeout"):
            if state in ("uncertain", "accepted"):
                if kind == "rejected":
                    cancelled = size
                state = "uncertain" if kind == "timeout" else kind
        elif kind == "execution":
            ident = event["execution"]
            if ident in seen:
                require(seen[ident] == event, "Execution conflict")
                continue
            require(
                state in ("accepted", "partial", "awaiting executions", "uncertain")
                and "cumulative" not in event,
                "No matching paper intent",
            )
            seen[ident] = event
            units, price = D(event["quantity"]), D(event["price"])
            require(
                units > 0
                and price > 0
                and qty + units + cancelled <= size
                and units * price <= cash,
                "Invalid incremental fill",
            )
            cash -= units * price
            qty += units
            state = (
                "filled"
                if qty == size
                else ("cancelled" if qty + cancelled == size else "awaiting executions")
                if cancelled
                else "partial"
            )
        elif kind == "cancel":
            require(
                state in ("partial", "accepted", "uncertain")
                and 0 < D(event["quantity"]) <= size - qty,
                "Cancellation mismatch",
            )
            cancelled = D(event["quantity"])
            state = "cancelled" if qty + cancelled == size else "awaiting executions"
        elif kind == "snapshot":
            residual = D(event["cash"]) - cash
            diffs.append(
                dict(
                    snapshot=event["label"],
                    residual=residual,
                    omitted_dividend=D(event["entitled"]),
                    resolved=not residual
                    and D(event["position"]) == qty
                    and D(event["open"]) == size - qty - cancelled,
                )
            )
        else:
            raise ValueError("Unsupported paper event")
    return clean(
        dict(
            state=state,
            executions=len(seen),
            quantity=qty,
            cash=cash,
            open=size - qty - cancelled,
            differences=diffs,
        )
    )


def record(engine, role, session, key, body):
    require(role == RUNNER, "Separate runner required")
    with engine.begin() as c:
        db = DB(c)
        db.lock()
        at = now(db)
        data = history(db, session)
        prior = db.one(
            "select body from sandbox_event where session=:s and identity=:k", s=session, k=key
        )
        if prior:
            require(prior["body"] == body, "Sandbox identity collision")
            return False
        reconcile([*data, body])
        seq = len(data) + 1
        db.run(
            """insert into sandbox_event values(:s,:i,:t,:k,cast(:b as jsonb),:d)""",
            s=session,
            i=seq,
            t=at,
            k=key,
            b=encode(body),
            d=digest([session, seq, key, at, body]),
        )
        return True


def run(engine, role, manual, exchange, session=SESSION):
    require(role == RUNNER and manual is True, "Use an explicit local sandbox intent")
    with engine.connect() as c:
        local_only(DB(c))

    def write(key, kind, **data):
        return record(engine, role, session, key, dict(kind=kind, **data))

    call(exchange, "GET", "/v2/account", {})
    request = dict(
        qty="10",
        symbol="FABX",
        side="buy",
        type="market",
        time_in_force="day",
        client_order_id=digest([ACCOUNT, session])[:32],
    )
    write("intent", "intent", manual=True, request=request)
    if write("dispatch", "dispatch"):
        try:
            result = call(exchange, "POST", "/v2/orders", request)
            write("ack", result["status"])
        except TimeoutError:
            write("timeout", "timeout")
    with engine.connect() as c:
        status = reconcile(history(DB(c), session))["state"]
    if status == "uncertain":
        call(exchange, "GET", "/v2/account", {})
        order = call(
            exchange,
            "GET",
            "/v2/orders:by_client_order_id",
            dict(client_order_id=request["client_order_id"]),
        )
        require(all(order[k] == v for k, v in request.items()), "Order identity differs")
        require(order["status"] in ("accepted", "rejected"), "Unrecognized acknowledgment")
        write("lookup", order["status"])
        status = order["status"]
    if status in ("rejected", "filled"):
        return
    for _ in range(2):
        write("exec-1", "execution", execution="exec-1", quantity="4", price="100")
    write("cancel", "cancel", quantity="6")
    for label, cash, div in (
        ("Close", "600", "0"),
        ("Dividend omitted", "600", "4"),
        ("Cash mismatch", "599", "4"),
    ):
        write(label, "snapshot", label=label, cash=cash, position="4", open="0", entitled=div)
