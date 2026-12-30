from concurrent.futures import ThreadPoolExecutor
from decimal import Decimal as D

import pytest

from app.core import DB
from app.paper.journal import Conflict
from app.review import activity as a
from app.review.economics import calculate, post
from app.review.examples import example, lab
from app.review.history import events, head


def preview(e, text):
    with e.connect() as c:
        body = a.preview(DB(c), *a.parse(text))
    with e.begin() as c:
        return a.stage(DB(c), body)


def confirm(e, draft):
    with e.begin() as c:
        db = DB(c)
        db.lock()
        return a.commit(db, draft["name"], draft["body"]["prior"])


def link(e, event, proposal="Lab-10"):
    with e.begin() as c:
        db = DB(c)
        db.lock()
        rev = head(db, "book", "Lab")["rev"]
        return a.save_links(db, "Lab", rev, a.allocate(db, "Lab", event, proposal, rev))["body"][
            "result"
        ]


def test_import_race_and_revisions(setup):
    e, s = setup
    with e.begin() as c:
        a.initialize(DB(c), lab())
    draft = preview(e, example("missing"))

    def attempt(_):
        try:
            return confirm(e, draft)["rev"]
        except Conflict as exc:
            return exc.status

    with ThreadPoolExecutor(2) as pool:
        assert sorted(pool.map(attempt, range(2))) == [2, 412]
    assert link(e, "Tape/F1")["gaps"]
    draft = preview(e, example())
    assert draft["body"]["duplicates"] == ["Tape/F1"]
    assert not confirm(e, draft)["body"]["result"]["paths"]
    r = link(e, "Tape/F2")
    assert not r["gaps"]
    for k, cash, nav in [
        ("model", 0, 1100),
        ("delayed", 82, 1072),
        ("hypothetical skip", 1000, 1000),
        ("observed", 388, 1048),
    ]:
        assert D(r["paths"][k]["cash"]) == cash and D(r["paths"][k]["equity"]) == nav
    parts = {c["path"]: c for c in r["comparisons"] if c["base"] == "model"}
    assert [
        D(parts["observed"][k]) for k in ("quantity", "timing", "execution", "fees", "gap")
    ] == [-40, -4, -6, -2, -52]
    assert D(parts["delayed"]["gap"]) == -28
    assert link(e, "Tape/F2", "unrelated")["comparisons"][-1]["unrelated"] == "13"
    rows = a.parse(example())[0]
    assert not preview(e, a.export(rows[::-1]))["body"]["added"]
    for text in (
        example().replace(",101,", ",102,"),
        example().replace("incremental", "cumulative"),
        example().replace(",1,2026", ",,2026"),
        example().replace("-04:00", ""),
        example().replace(",101,", ",NaN,"),
    ):
        bad = preview(e, text)
        with pytest.raises(Conflict):
            confirm(e, bad)
    confirm(e, preview(e, example("correction")))
    assert link(e, "Tape/F3")["gaps"]
    confirm(e, preview(e, example("restore")))
    assert link(e, "Tape/F4")["cash"] == "388"
    with e.connect() as c:
        assert len(events(DB(c), "execution")) == 5


def test_actions_and_cash():
    spec = lab()
    rows = a.active(a.parse(example())[0])[:2]
    spec["actions"] = [dict(day="2026-08-05", kind="split", asset="FABX", value="2")]
    rows[1]["total"] = "20"
    assert post(spec, rows)["values"][-1]["quantity"][0] == 10
    assert a.original_units(spec, spec["proposals"][0], rows[1]) == 1
    rows[1]["total"] = "10"
    spec["actions"] = [
        dict(day="2026-08-05", kind="dividend", asset="FABX", value="2", payment="2026-08-06")
    ]
    rows[1].update(side="sell", order="B")
    values = post(spec, rows)["values"]
    assert values[-2]["unsettled"] == 205 and values[-2]["receivable"] == 8
    assert values[-1]["cash"] == 1000 - 405 + 205 + 8
    spec["bars"][-1]["flow"] = "1000"
    assert post(spec, [])["values"][-1]["wealth"] == 1
    assert not calculate(spec, rows, {})["comparisons"]
    rows.append(dict(rows[0], order="C", executed=rows[1]["executed"], quantity="6", price="100"))
    with pytest.raises(Conflict):
        post(spec, rows)


def test_reverse_and_unknown_instrument(setup):
    e, _ = setup
    with e.begin() as c:
        a.initialize(DB(c), lab())
    first = a.parse(example())[0][0]
    confirm(e, preview(e, a.export([first])))
    reverse = dict(first, kind="reverse", reference="F1", event="undo")
    result = confirm(e, preview(e, a.export([reverse])))
    assert result["body"]["result"]["cash"] == "1000" and not result["body"]["active"]
    for row in (
        dict(reverse, event="second"),
        dict(first, event="other", asset="UNKNOWN"),
        dict(first, event="B", quantity="11"),
        dict(first, event="third", reference="F1"),
    ):
        assert preview(e, a.export([row]))["body"]["errors"]


def test_split_neutral_attribution_and_reversal():
    from app.review.economics import bridge

    spec = lab()
    spec["actions"] = [dict(day="2026-08-05", kind="split", asset="FABX", value="2")]
    for b in spec["bars"][2:]:
        b["open"][0] = b["close"][0] = "50"
    first = a.parse(example())[0][0]
    second = dict(first, event="F2")
    reverse = dict(first, event="undo", kind="reverse", reference="F1")
    end = post(spec, a.active([first, second, reverse]))["values"][-1]
    assert (end["cash"], end["quantity"][0], end["nav"]) == (595, 8, 995)
    after = dict(
        first,
        executed="2026-08-05T15:00:00Z",
        quantity="8",
        total="8",
        price="50",
        fee="0",
        settlement="2026-08-05",
    )
    assert not any(bridge(spec, post(spec, [after]), set()).values())


def test_ambiguous_intrasecond_funding_and_wipeout(setup):
    e, _ = setup
    with e.begin() as c:
        a.initialize(DB(c), lab())
    first = dict(a.parse(example())[0][0], quantity="10", price="99", settlement="2026-08-04")
    sale = dict(first, order="B", event="F2", side="sell")
    assert preview(e, a.export([first, sale]))["body"]["errors"]
    assert preview(
        e,
        a.export(
            [
                dict(first, price="1", fee="990"),
                dict(sale, price="1", fee="10", executed="2026-08-04T15:00:00Z"),
            ]
        ),
    )["body"]["errors"]
