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
        db.run("""update analyst_policy set proof=clock_timestamp(), version='fixture/1',
          rights=jsonb_build_object('store',true,'process',true,'model',true,'display',true,
          'export',false,'expires','2100-01-01T00:00:00+00:00')""")
        db.run(
            "truncate analyst_job,history_bridge,history_snapshot,history_chunk,provider_demo,provider_result,provider_attempt,provider_lease,provider_file,stream_control,stream_policy,stream_quota,review_visibility,sandbox_event,extraction_reservation,paper_visibility,draft,availability,entity,version,command,poll,incident,work,scheduled,delivery,inbox,throttle cascade"
        )
        db.run(
            "update workspace set review_time=null,paper_time=null,simulated=null,heartbeat=null,duplicates=0"
        )
    yield engine, s
    engine.dispose()
