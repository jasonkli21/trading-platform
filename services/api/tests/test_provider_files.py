import json

import pytest

from app.core import DB, encode
from app.integrations.files import examples, intake, normalize
from app.integrations.policy import Denied
from app.paper.journal import latest
from app.storage import store, verify


def test_equivalence(setup):
    m, files = examples()
    ids = set()
    for fmt, raw in files.items():
        args = (*setup, m, raw, fmt)
        token = intake(*args)["preview"]
        ids.add(intake(*args, token)["dataset"])
        assert intake(*args, token)["dataset"] in ids
    assert len(ids) == 1
    with setup[0].connect() as c:
        db = DB(c)
        row = latest(db, "LocalDaily")
        verify(store(setup[1]), row["digest"], row["generation"])
        assert len(db.all("select distinct bytes_digest from provider_file")) == 3
    with pytest.raises(Denied, match="Revision"):
        intake(*setup, m, files["json"].replace(b"103", b"105"), "json")
    m, files = examples(revision=2)
    args = (*setup, m, files["json"].replace(b"103", b"105"), "json")
    token = intake(*args)["preview"]
    with pytest.raises(Denied, match="Stale"):
        intake(*setup, m, files["csv"], "csv", token)
    assert intake(*args, token)["dataset"] not in ids


@pytest.mark.parametrize("fmt", ["csv", "json", "parquet"])
def test_bad_file(setup, fmt):
    m, f = examples(True)
    for raw in [f[fmt], b"broken"]:
        with pytest.raises(Denied):
            intake(*setup, m, raw, fmt)
    with setup[0].connect() as c:
        assert not latest(DB(c), "LocalDaily")


@pytest.mark.parametrize(
    "bad",
    [
        {"open": 1.2},
        {"close": "1.000000001"},
        {"day": "2026-02-30"},
        {"x": "unexpected"},
        {"asset": "FABX"},
        {"known": "2026-01-01"},
    ],
)
def test_invalid(bad):
    m, f = examples()
    rows = json.loads(f["json"])
    rows[0].update(bad)
    with pytest.raises(Denied):
        normalize(m, encode(rows).encode(), "json")
