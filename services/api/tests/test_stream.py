import random
from concurrent.futures import ThreadPoolExecutor
from dataclasses import replace
from datetime import datetime, timedelta
from decimal import Decimal
from time import monotonic

import pytest

from app.core import DB, iso
from app.demo import seed
from app.paper.journal import Conflict
from app.stream import projection
from app.stream.delivery import dispatch, drain
from app.stream.filings import poll
from app.stream.fixtures import OPEN, TAPE, clock, exchange, frame, snapshot, wire
from app.stream.journal import Collector, configure, control, once, transaction
from app.stream.policy import Policy, quiet
from app.stream.recovery import recover
from app.stream.reference import reference
from app.stream.verify import verify
from app.stream.wire import MIN, Fault, decode, handshake


def query(setup, sql):
    with transaction(*setup, False) as db:
        return db.all(sql)


def items(setup):
    return query(setup, "select * from stream_alert join stream_intent using(id) order by position")


def series(setup, symbol="FABX"):
    return query(setup, "select state from stream_control")[0]["state"]["series"][symbol]


def replay(setup):
    with transaction(*setup, False) as db:
        return verify(db)


def opening(setup, p=None, shadow=False):
    c = Collector(*setup)
    symbols = ["FABX", "LAB0"]
    c.connect(
        symbols,
        OPEN,
        exchange,
        initial=p or Policy(symbols=symbols, quiet=False, channel="capture"),
        shadow=shadow,
    )
    c.receive(frame(*(wire(i, 100, s) for i in range(6) for s in symbols)), clock(5))
    assert not drain(*setup)
    assert series(setup)["last"] == [True, "1", False, "baseline"]
    return c


def send(c, i, value, kind="b", at=None, symbol="FABX"):
    c.receive(frame(wire(i, value, symbol, kind)), at or clock(i))
    return drain(c.engine, c.s)


def change(setup, p):
    with transaction(*setup) as db:
        configure(db, control(db), p)


def test_tape_and_replay(setup):
    c = opening(setup)
    for i in range(6, 11):
        assert len(send(c, i, TAPE[i])) == int(i == 6)
        assert not send(c, i, TAPE[i])
        assert replay(setup)
    assert [(x["status"], x["reason"]) for x in items(setup)] == [
        ("accepted", None),
        ("suppressed", "cooldown"),
    ]
    assert series(setup)["duplicates"] == 5
    assert not query(setup, "select * from delivery")
    assert query(setup, "select simulated,review_time,paper_time from workspace") == [
        dict(simulated=None, review_time=None, paper_time=None)
    ]
    assert items(setup)[0]["body"]["proof"]["percent"] == "-2.00"


def test_correction_ambiguity_and_return(setup):
    c = opening(setup)
    send(c, 6, 98)
    original = items(setup)[0]
    at = OPEN + 7 * MIN + timedelta(seconds=30)
    assert send(c, 6, 99.5, "u", at)
    assert not send(c, 6, 99.5, "u", at)
    assert not send(c, 6, 98, "b", at)
    assert series(setup)["status"] == "quarantined"
    recover(c, "FABX", at, *snapshot([100] * 6 + [99.5]))
    assert not drain(*setup)
    first, second = items(setup)
    assert original == first and second["previous"] == first["id"]
    assert second["body"]["kind"] == "withdrawal" and Decimal(
        second["body"]["proof"]["percent"]
    ) == Decimal("-.5")
    recover(c, "FABX", at, *snapshot([100] * 6 + [98]))
    assert not drain(*setup)
    assert items(setup)[-1]["revision"] == 3 and items(setup)[-1]["reason"] == "reconstruction"
    assert series(setup)["bars"][iso(OPEN + 6 * MIN)]["revision"] == 3
    replay(setup)


def test_quiet_batch_withdrawal(setup):
    c = opening(
        setup, Policy(channel="capture", zone="America/New_York", start="09:38", end="10:00")
    )
    assert send(c, 6, 98)
    assert not send(c, 7, 98)
    c.receive(
        frame(wire(6, 99.5, kind="u"), wire(7, 99.5, kind="u")),
        OPEN + 8 * MIN + timedelta(seconds=30),
    )
    assert not drain(*setup)
    assert [x["reason"] for x in items(setup)] == [None, "quiet hours"]
    assert replay(setup)


def test_dst_and_thresholds():
    p = Policy(zone="America/New_York", start="01:30", end="03:00").model_dump()
    for value, expected in [
        ("11-01T05:30", True),
        ("11-01T06:30", True),
        ("11-01T08:00", False),
        ("03-08T06:59", True),
        ("03-08T07:00", False),
    ]:
        assert quiet(p, datetime.fromisoformat("2026-" + value + "+00:00")) == expected
    assert quiet(Policy().model_dump(), datetime.fromisoformat("2026-08-04T05:00+00:00"))
    for price, action in [
        ("98.00000001", "steady"),
        ("98", "crossing"),
        ("97.99999999", "crossing"),
    ]:
        tape = {iso(OPEN + i * MIN): "100" if i != 6 else price for i in range(7)}
        rules = {k: [200, 100, 15] for k in tape}
        assert projection.windows(tape, rules)[max(tape)][3] == action
        rules[max(tape)] = [199, 100, 15]
        assert projection.windows(tape, rules)[max(tape)][3] == "baseline"


def test_late_denominator_changes_later_episode(setup):
    c = opening(setup)
    assert send(c, 6, 98)
    assert send(c, 1, 99, "u", clock(6))
    assert items(setup)[-1]["body"]["kind"] == "withdrawal"
    assert items(setup)[-1]["body"]["proof"]["bars"][-1]["close"] == "98"
    replay(setup)


@pytest.mark.parametrize(
    "reason", ["minimum urgency", "muted", "shadow", "stale", "emergency stop"]
)
def test_suppression(setup, reason):
    c = opening(
        setup,
        Policy(
            quiet=False,
            channel="capture",
            minimum="critical" if reason == "minimum urgency" else "important",
            market=reason != "muted",
            stopped=reason == "emergency stop",
        ),
        reason == "shadow",
    )
    assert not send(c, 6, 98, at=clock(8) if reason == "stale" else clock(6))
    assert items(setup)[0]["reason"] == reason
    replay(setup)


def test_independent_scope_and_filing(setup):
    seed(*setup, "brief")
    c = opening(setup)
    assert not send(c, 7, 98)
    assert series(setup)["reason"] == "missing interval"
    assert send(c, 6, 98, at=clock(7), symbol="LAB0")
    seed(*setup, "amending")
    while poll(*setup):
        drain(*setup)
    assert query(setup, "select state->>'research' r from stream_control")[0]["r"] == "pending"
    assert len(items(setup)) == 1
    seed(*setup, "corrected")
    assert poll(*setup)
    assert drain(*setup)
    assert not poll(*setup)
    f = items(setup)[1]["body"]["proof"]
    assert list(map(Decimal, [f["before"]["change"], f["after"]["change"], f["delta"]])) == [
        -10,
        2,
        12,
    ]
    seed(*setup, "quiet")
    assert len(query(setup, "select * from report")) == 3
    replay(setup)


def test_no_retroactive_filing(setup):
    seed(*setup, "corrected")
    opening(setup)
    assert not poll(*setup)
    assert not items(setup)


def test_gap_restart_and_fresh(setup):
    c = opening(setup)
    old = Collector(*setup)
    old.token, old.symbols = c.token, c.symbols
    c.drop(clock(5))
    with pytest.raises(Conflict):
        c.connect(c.symbols, clock(5), exchange)
    c.connect(c.symbols, clock(11), exchange)
    with pytest.raises(Conflict):
        send(old, 6, 98, at=clock(11))
    start = monotonic()
    recover(c, "FABX", clock(12), *snapshot(TAPE + [100, 100]))
    assert not drain(*setup)
    print("Repair ms", 1000 * (monotonic() - start))
    assert series(setup)["recoveries"] == 1
    assert [a["reason"] for a in items(setup)] == ["coverage blocked · historical"] * 2
    for i in range(13, 27):
        assert not send(c, i, 100)
    assert send(c, 27, 98)
    replay(setup)


@pytest.mark.parametrize(
    "case", ["denied", "wrong", "empty", "missing", "mismatch", "tail", "quota"]
)
def test_repair_faults(setup, case):
    c = opening(setup)
    prices = [100] * 6 + [None if case == "empty" else 98]
    fetch, truth = snapshot(prices, feed="sip" if case == "wrong" else "iex")
    if case == "mismatch":
        truth[max(truth)] = "97"
    if case == "quota":
        with transaction(*setup) as db:
            db.run("insert into stream_quota(generation) select 1 from generate_series(1,30)")

    def reply(req):
        assert req["feed"] == "iex" and req["adjustment"] == "raw" and req["timeframe"] == "1Min"
        if case == "denied" or (case == "missing" and req["page_token"]):
            return 403, b""
        if case == "tail" and not req["page_token"]:
            c.receive(frame(wire(6, 98)), clock(6))
        return fetch(req)

    recover(c, "FABX", clock(6), reply, truth)
    assert not drain(*setup)
    assert not items(setup)
    st = series(setup)
    assert st["status"] == ("warming" if case == "empty" else "quarantined")
    if case == "mismatch":
        with pytest.raises(Conflict, match="reference mismatch"):
            replay(setup)
    else:
        replay(setup)


def test_overflow_and_rebuild(setup):
    c = opening(setup)
    c.heartbeat(clock(7))
    c.heartbeat(clock(8))
    c.receive(frame(*(wire(i) for i in range(9, 42))), clock(41))
    drain(*setup)
    st = series(setup)
    assert st["incidents"] == 1 and st["dropped"] == 33 and not st["buffer"]
    assert st["watermark"] == iso(OPEN + 5 * MIN)
    recover(c, "FABX", clock(41), *snapshot([100] * 42))
    assert not drain(*setup) and series(setup)["recoveries"] == 1
    replay(setup)


def test_claim_crash_race_and_optout(setup):
    c = opening(setup)
    c.receive(frame(wire(6, 98)), clock(6))
    with pytest.raises(SystemExit):
        once(*setup, before_commit=lambda: exit(1))
    assert not items(setup)
    with ThreadPoolExecutor(2) as pool:
        assert sum(pool.map(lambda _: once(*setup), range(2))) == 1
    change(setup, Policy(stopped=True))
    change(setup, Policy(channel="capture", quiet=False))
    assert not drain(*setup)
    assert items(setup)[0]["reason"] == "policy changed"
    assert not send(c, 6, 99.5, "u")
    assert items(setup)[1]["reason"] == "hidden original"
    replay(setup)


@pytest.mark.parametrize("outcome", ["unknown", "rejected", "late"])
def test_attempts(setup, outcome):
    c = opening(setup)
    c.receive(frame(wire(6, 98)), clock(6))
    once(*setup)
    if outcome == "late":
        c.heartbeat(clock(8))
    else:
        with transaction(*setup) as db:
            assert not dispatch(db, "capture", outcome=outcome)
    assert bool(drain(*setup)) == (outcome == "rejected")
    assert not drain(*setup)
    assert (
        items(setup)[0]["status"]
        == {"unknown": "uncertain", "rejected": "accepted", "late": "expired"}[outcome]
    )
    replay(setup)


def test_held_and_stale_paths(setup, monkeypatch):
    e, s = setup
    for settings in [
        replace(s, mode="connected"),
        replace(s, role="worker"),
        replace(s, env={"HOSTED": "1"}),
    ]:
        with pytest.raises(Conflict):
            opening((e, settings))
    c = opening(setup)
    c.receive(frame(wire(6, 98)), clock(6))
    with pytest.raises(Conflict):
        once(*setup, before_commit=lambda: c.drop(clock(6)))
    assert not drain(*setup)
    assert items(setup)[0]["reason"] == "coverage blocked"
    with pytest.raises(Conflict), transaction(*setup) as db:
        configure(db, control(db), Policy())
        monkeypatch.setenv("ROLE", "worker")
    monkeypatch.delenv("ROLE")
    with e.begin() as conn:
        DB(conn).run("update workspace set mode='connected'")
    try:
        with pytest.raises(RuntimeError):
            drain(*setup)
        with pytest.raises(RuntimeError):
            poll(*setup)
        with pytest.raises(RuntimeError):
            c.connect(c.symbols, clock(7), exchange)
    finally:
        with e.begin() as conn:
            DB(conn).run("update workspace set mode='test'")


def test_reference_detects_corruption(setup, monkeypatch):
    c = opening(setup)
    live = projection.windows

    def corrupt(tape, settings):
        result = live(tape, settings)
        result[max(result)][1] = "bad"
        return result

    monkeypatch.setattr(projection, "windows", corrupt)
    assert not send(c, 6, 98)
    assert series(setup)["mismatch"]["start"] == iso(OPEN + 6 * MIN)
    monkeypatch.setattr(projection, "windows", live)
    with pytest.raises(Conflict, match="divergence"):
        replay(setup)


def test_randomized_boundaries_and_repair(setup):
    c = opening(setup, shadow=True)
    rng = random.Random(4817)
    prices = [100] * 6
    for i in range(6, 36, 3):
        prices.extend(rng.choices([97, 98, 99, 100, 102], k=3))
        rows = [wire(j, prices[j]) for j in range(i, i + 3)]
        rng.shuffle(rows)
        c.receive(frame(*rows, rows[0]), clock(i + 2))
        drain(*setup)
        if i % 2 == 0:
            j = rng.randrange(i, i + 3)
            prices[j] = 101
            send(c, j, 101, "u", clock(i + 2))
        _, truth = snapshot(prices)
        expected = reference(truth, {k: [200, 100, 15] for k in truth})
        assert series(setup)["last"] == expected[max(truth)]
        replay(setup)
    recover(c, "FABX", clock(35), *snapshot(prices))
    drain(*setup)
    assert not [r for r in items(setup) if r["status"] == "accepted"]
    replay(setup)


def test_protocol():
    for raw in (
        b"{}",
        b"x" * 65537,
        b'[{"T":"error","code":407}]',
        frame(wire(0, symbol="OTHER")),
        frame(wire(0, kind="t")),
        frame(dict(wire(0), v=-1)),
        frame(dict(wire(0), h=1)),
        frame(wire(1)),
        frame(wire(0)).replace(b"100,", b"NaN,"),
    ):
        with pytest.raises(Fault):
            decode(raw, ["FABX"], clock(0))
    for start in ("2026-07-03T14:00+00:00", "2026-11-27T18:00+00:00"):
        t = datetime.fromisoformat(start)
        with pytest.raises(Fault):
            decode(frame(wire(0, start=t)), ["FABX"], t + MIN)
    with pytest.raises(Fault):
        handshake(["FABX"], lambda req: b'[{"T":"success","msg":"authenticated"}]')
    with pytest.raises(Fault):
        handshake(["FABX"], lambda req: b'[{"T":"error","code":406}]')


def test_api_cursors_and_permissions(setup):
    from fastapi.testclient import TestClient

    from app.http import create_app

    e, s = setup
    assert "/v1/alerts" not in create_app(replace(s, mode="connected")).openapi()["paths"]
    with TestClient(
        create_app(s), base_url="http://127.0.0.1", client=("127.0.0.1", 1000)
    ) as client:
        assert client.get("/v1/alerts/stream").json()["run"] is None
        c = opening(setup, Policy(channel="foreground", quiet=False))
        pulse = client.get("/v1/alerts/stream").json()
        url = "/v1/alerts/stream?run=" + pulse["run"]
        send(c, 6, 98)
        position = items(setup)[0]["position"]
        cursor = url + "&cursor=" + str(position - 1)
        assert client.get(cursor).json()["ids"] == [position]
        assert client.get(url + "&cursor=99999999").json()["reset"]
        h = {"Idempotency-Key": "one", "X-Research": "1", "If-Match": "1"}
        receive = f"/v1/alerts/{position}/receive?run=" + pulse["run"]
        assert (
            client.post(
                receive, json={}, headers={**h, "Origin": "https://foreign.invalid"}
            ).status_code
            == 403
        )
        assert client.post(receive, json={}, headers=h).json()["accepted"]
        assert not client.post(receive, json={}, headers=h).json()["accepted"]
        assert not client.post(receive, json={}, headers={**h, "Idempotency-Key": "two"}).json()[
            "accepted"
        ]
        assert not client.get(cursor).json()["ids"]
        assert client.post("/v1/alert-preferences/stop", json={}, headers=h).status_code == 409
        route = "/v1/alert-preferences"
        h["Idempotency-Key"] = "three"
        for body in [
            dict(channel="email"),
            dict(zone="bad/time"),
            dict(symbols=["LAB1"]),
            dict(quiet=True, start="07:00"),
        ]:
            assert client.put(route, json=body, headers=h).status_code == 422
        saved = client.put(route, json={}, headers=h)
        assert saved.status_code == 200
        assert client.put(route, json={}, headers=h).json() == saved.json()
        assert (
            client.put(route, json={}, headers={**h, "Idempotency-Key": "four"}).status_code == 412
        )
        for action in ("read", "dismissed"):
            recorded = client.post(
                f"/v1/alerts/{position}/acknowledge?action={action}",
                json={},
                headers={**h, "Idempotency-Key": action},
            )
            assert recorded.json()["action"] == action
        assert len(query(setup, "select * from stream_read")) == 2
        assert client.get("/v1/stream/health").json()["accepted"] == 1
        assert client.get("/v1/alerts").json()["items"][0]["status"] == "accepted"
        replay(setup)


def test_cursor_and_intent_corruption(setup):
    c = opening(setup)
    assert send(c, 6, 98)
    with transaction(*setup) as db:
        db.run("update stream_intent set status='queued'")
    with pytest.raises(Conflict, match="Intent mismatch"):
        replay(setup)
    with transaction(*setup) as db:
        db.run("update stream_control set state='{}'")
    with pytest.raises(Conflict, match="state mismatch"):
        replay(setup)


def test_backpressure_and_fence(setup):
    from app.stream.journal import CAPACITY

    c = opening(setup)
    for _ in range(CAPACITY + 1):
        c.receive(frame(wire(6, 98)), clock(6))
    assert not query(setup, "select * from stream_control where connected")
    with pytest.raises(Conflict):
        send(c, 7, 98)
    for _ in range(5):
        assert not drain(*setup)
    assert query(setup, "select state->'lost' lost from stream_control")[0]["lost"] == 1
    assert items(setup)[0]["reason"] == "coverage blocked"
    replay(setup)


def test_transport_misses_and_scoped_halt(setup):
    c = opening(setup)
    c.suspend("LAB0", clock(5), "halted")
    assert send(c, 6, 98)
    assert not send(c, 6, 98, symbol="LAB0")
    assert series(setup, "LAB0")["reason"] == "halted"
    c.heartbeat(clock(6), alive=False)
    assert query(setup, "select * from stream_control where connected")
    c.heartbeat(clock(7), alive=False)
    drain(*setup)
    assert series(setup)["incidents"] == 1
    assert not query(setup, "select * from stream_control where connected")
    replay(setup)


def test_recheck_tail_before_promotion(setup):
    c = opening(setup)
    recover(c, "FABX", clock(6), *snapshot([100] * 6 + [98]))
    assert once(*setup) and once(*setup)
    once(*setup, before_commit=lambda: c.receive(frame(wire(7)), clock(7)))
    assert not drain(*setup)
    assert series(setup)["reason"] == "tail changed · retry"
    assert not items(setup)
    replay(setup)


def test_cooldown_boundary_and_early_close(setup):
    c = opening(setup, Policy(channel="capture", quiet=False, cooldown=3))
    for i in range(6, 10):
        assert bool(send(c, i, TAPE[i])) == (i in (6, 9))
    start = datetime.fromisoformat("2026-11-27T14:30+00:00")
    for i in range(0, 210, 70):
        c.receive(
            frame(*(wire(j, 98 if j == 209 else 100, start=start) for j in range(i, i + 70))),
            start + (i + 70) * MIN,
        )
        assert not drain(*setup)
    a = items(setup)[-1]
    assert a["reason"] == "stale" and a["body"]["expires"] == "2026-11-27T18:00:00+00:00"
    replay(setup)


def test_deny_raw_dispatch(setup):
    c = opening(setup)
    c.receive(frame(wire(6, 98)), clock(6))
    once(*setup)
    with setup[0].begin() as conn, pytest.raises(Conflict):
        dispatch(DB(conn), "capture")
    with transaction(*setup) as db, pytest.raises(Conflict):
        dispatch(db, "email")
    assert drain(*setup)
    replay(setup)


def test_review_silence_during_active_feed(setup):
    c = opening(setup)
    send(c, 6, 100, symbol="LAB0")
    send(c, 7, 100, symbol="LAB0")
    assert series(setup)["status"] == "uncertain"
    assert series(setup, "LAB0")["status"] == "healthy"
    replay(setup)


def test_review_queued_across_repair(setup):
    c = opening(setup)
    c.receive(frame(wire(6, 98)), clock(6))
    assert once(*setup)
    c.suspend("FABX", clock(6), "halted")
    recover(c, "FABX", clock(6), *snapshot([100] * 6 + [98]))
    assert not drain(*setup)
    assert items(setup)[0]["reason"] == "coverage blocked"
    replay(setup)


def test_review_mixed_frame(setup):
    c = opening(setup)
    c.receive(frame(wire(0, 101, kind="u"), wire(6, 98)), clock(6))
    assert len(drain(*setup)) == 1
    replay(setup)


def test_review_unchanged_direction_and_stale_update(setup):
    c = opening(setup)
    assert send(c, 6, 98)
    assert not send(c, 1, 101, "u", clock(6))
    assert items(setup)[-1]["body"]["kind"] == "update"
    assert items(setup)[-1]["body"]["proof"]["bars"][0]["close"] == "101"
    recover(c, "FABX", clock(6), *snapshot([100] * 6 + [98]))
    assert not drain(*setup)
    assert not send(c, 1, 101, "u", clock(6))
    assert series(setup)["status"] == "quarantined"
    replay(setup)


def test_review_audit_fences_unseen_update(setup):
    c = opening(setup)
    assert send(c, 6, 98)
    recover(c, "FABX", clock(6), *snapshot([100] * 6 + [98]))
    assert not drain(*setup)
    assert not send(c, 6, 99.5, "u", clock(6))
    assert series(setup)["status"] == "quarantined"
    replay(setup)


def test_review_delayed_filing(setup):
    seed(*setup, "brief")
    opening(setup)
    seed(*setup, "quiet")
    while poll(*setup):
        pass
    assert not drain(*setup)
    assert items(setup)[0]["reason"] == "stale"
    replay(setup)


def test_review_edit_before_poll(setup):
    seed(*setup, "brief")
    opening(setup)
    seed(*setup, "corrected")
    change(setup, Policy(channel="capture", quiet=False, cooldown=1))
    while poll(*setup):
        pass
    assert not drain(*setup)
    assert items(setup)[0]["reason"] == "policy changed"
    replay(setup)


def test_review_missing_control(setup):
    c = opening(setup)
    send(c, 6, 98)
    with transaction(*setup) as db:
        db.run("delete from stream_control")
    with pytest.raises(Conflict):
        replay(setup)


def test_review_wall_deadline(setup, monkeypatch):
    from app.stream import journal

    c = opening(setup)
    received = journal.utc() - timedelta(seconds=118)
    monkeypatch.setattr(journal, "utc", lambda: received)
    assert not send(c, 6, 98)
    assert items(setup)[0]["status"] == "expired"
    replay(setup)


def test_review_daily_email_grants_nothing(setup):
    from app.config import PREF, Preferences, save

    with transaction(*setup) as db:
        save(db, OPEN, "preferences", Preferences(email=True), PREF, recipient="capture")
    c = opening(setup, Policy(quiet=False))
    assert not send(c, 6, 98)
    assert items(setup)[0]["reason"] == "history only"
    assert not query(setup, "select * from delivery")
    assert not query(setup, "select * from stream_attempt")
    replay(setup)


def test_review_pending_filing_expires_before_dispatch(setup):
    seed(*setup, "brief")
    opening(setup)
    seed(*setup, "corrected")
    while poll(*setup):
        pass
    seed(*setup, "quiet")
    assert not drain(*setup)
    assert items(setup)[0]["status"] == "expired"
    replay(setup)


def test_review_stale_generation_in_control(setup):
    opening(setup)
    with transaction(*setup) as db:
        db.run("update stream_control set generation=generation+1")
    with pytest.raises(Conflict):
        replay(setup)


def test_review_correction_before_first_handoff(setup):
    c = opening(setup)
    c.receive(frame(wire(6, 98)), clock(6))
    c.receive(frame(wire(1, 101, kind="u")), clock(6))
    assert drain(*setup) == ["FABX-1785850620/2"]
    assert items(setup)[0]["reason"] == "superseded"
    assert send(c, 6, 100, kind="u") == ["FABX-1785850620/3"]
    replay(setup)


def test_review_takeover_during_page(setup):
    c = opening(setup)
    successor = Collector(*setup)
    fetch, truth = snapshot([100] * 6 + [98])

    def transfer(request):
        successor.connect(c.symbols, clock(6), exchange, takeover=True)
        return fetch(request)

    with pytest.raises(Conflict, match="fenced"):
        recover(c, "FABX", clock(6), transfer, truth)
    with pytest.raises(Conflict, match="fenced"):
        send(c, 6, 98)
    assert not drain(*setup)
    assert series(setup)["status"] == "uncertain"
    recover(successor, "FABX", clock(6), fetch, truth)
    assert not drain(*setup)
    assert items(setup)[0]["reason"] == "coverage blocked · historical"
    assert replay(setup)


def test_review_health_beyond_projection(setup):
    from fastapi.testclient import TestClient

    from app.http import create_app

    seed(*setup, "brief")
    c = opening(setup)
    with TestClient(
        create_app(setup[1]), base_url="http://127.0.0.1", client=("127.0.0.1", 1000)
    ) as client:

        def health():
            return client.get("/v1/stream/health").json()

        c.suspend("FABX", clock(5), "halted")
        assert health()["coverage"]["FABX"]["status"] != "healthy"
        drain(*setup)
        seed(*setup, "corrected")
        assert health()["research"] == "pending"
        while poll(*setup):
            drain(*setup)
        assert health()["research"] == "reversal"
        assert health()["coverage"]["LAB0"]["status"] != "healthy"


def test_review_cursor_counts_records_not_identity_gaps(setup):
    from fastapi.testclient import TestClient

    from app.http import create_app

    c = opening(setup, Policy(channel="foreground", quiet=False))
    with TestClient(
        create_app(setup[1]), base_url="http://127.0.0.1", client=("127.0.0.1", 1000)
    ) as client:
        initial = client.get("/v1/alerts/stream").json()
        assert initial["cursor"] == 0
        with transaction(*setup) as db:
            db.run(
                "select nextval(pg_get_serial_sequence('stream_alert','position')) from generate_series(1,41)"
            )
        send(c, 6, 98)
        pulse = client.get("/v1/alerts/stream", params=dict(run=initial["run"], cursor=0)).json()
        assert not pulse["reset"]
        assert pulse["ids"] == [items(setup)[0]["position"]]
        tape = [100] * 6 + [98, 100, 100, 100, 100, 100] * 41
        recover(c, "FABX", clock(len(tape) - 1), *snapshot(tape))
        assert not drain(*setup)
        assert len(items(setup)) == 41
        for cursor, reset in [(0, True), (pulse["cursor"], False)]:
            catchup = client.get(
                "/v1/alerts/stream", params=dict(run=initial["run"], cursor=cursor)
            ).json()
            assert catchup["reset"] is reset
            assert not catchup["ids"]
        replay(setup)
