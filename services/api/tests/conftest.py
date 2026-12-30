import pytest

from app.core import DB, Settings, database


@pytest.fixture
def setup(tmp_path, monkeypatch):
    monkeypatch.setenv("MODE", "test")
    monkeypatch.setenv("OBJECTS", str(tmp_path))
    s = Settings.load()
    engine = database(s)
    with engine.begin() as c:
        db = DB(c)
        db.check(s)
        db.run(
            "truncate paper_visibility,draft,availability,entity,version,command,poll,incident,work,scheduled,delivery,inbox,throttle cascade"
        )
        db.run("update workspace set paper_time=null,simulated=null,heartbeat=null,duplicates=0")
    yield engine, s
    engine.dispose()
