from dataclasses import replace

import pytest

from app.core import DB, encode
from app.integrations.cli import walkthrough
from app.integrations.peer import Peer
from app.integrations.policy import Denied
from app.integrations.status import doctor


def test_replay_and_secrets(setup, caplog, monkeypatch):
    import socket

    resolve = socket.getaddrinfo

    def local(host, *args, **kwargs):
        if host not in ("127.0.0.1", "::1", "localhost", None):
            pytest.fail("External DNS attempted")
        return resolve(host, *args, **kwargs)

    monkeypatch.setattr(socket, "getaddrinfo", local)
    e, s = setup
    summary = walkthrough(e, s, True)
    with e.connect() as c:
        db = DB(c)
        values = encode([r.model_dump() for r in doctor(replace(s, env=Peer.credentials), db)])
        for table in (
            "provider_attempt",
            "provider_result",
            "provider_file",
            "provider_demo",
            "stream_input",
            "evidence",
            "report",
        ):
            values += encode(db.all("select * from " + table))
        for secret in Peer.credentials.values():
            assert secret not in values + caplog.text + encode(summary)
            assert all(
                secret.encode() not in p.read_bytes() for p in s.objects.iterdir() if p.is_file()
            )

    def reject(*args):
        pytest.fail("Unexpected peer")

    monkeypatch.setattr(Peer, "__init__", reject)
    assert summary == walkthrough(e, s, False) == walkthrough(e, s, True)
    with e.begin() as c:
        DB(c).run("update provider_result set body='{}' where operation='observations'")
    with pytest.raises(Denied, match="Provenance"):
        walkthrough(e, s, False)
