from datetime import datetime
from decimal import Decimal
from typing import Annotated, Literal
from uuid import UUID

from fastapi import APIRouter, Depends, Query, Request
from fastapi.responses import JSONResponse

from ..core import DB, clean
from ..storage import prepare, store
from . import journal as j
from . import views as v
from .examples import example, example_snapshot
from .inputs import History, Pending, Review, Snapshot, Transition, Trial
from .rules import POLICY


def package(storage, history):
    _, key, generation = prepare(storage, [history.model_dump()])[0]
    return clean(history.info()), key, generation


def detail(db, ident):
    t = j.trial(db, ident)
    stages = db.all("select * from stage where trial=:i order by rev desc", i=ident)
    runs = db.all(
        """select r.id,r.at,r.forward,r.digest,w.reason,p.summary,
         case when w.state='ready' then 'queued' when w.state='leased' then 'running'
         else coalesce(p.summary->>'verdict',w.state) end state
         from paper_run r join work w on r.job=w.key left join paper_result p on r.id=p.run
         where r.trial=:i order by r.at desc,r.forward desc""",
        i=ident,
    )
    return dict(t, stages=stages, runs=runs)


def mount(app, engine, s):
    from ..http import Key, Match, command

    enabled = s.env.get("PAPER") != "off"
    storage = store(s)

    @app.exception_handler(j.Conflict)
    async def problem(request, exc):
        return JSONResponse({"detail": {"reason": "paper", "message": exc.message}}, exc.status)

    router = APIRouter(prefix="/v1")

    def tx(request: Request):
        write = request.method != "GET"
        with engine.begin() as c:
            db = DB(c)
            if write:
                j.require(enabled, "Paper work paused")
                db.lock()
                db.run(
                    "update workspace set paper_time=paper_time+interval '1 microsecond' where paper_time is not null"
                )
            else:
                db.run("set transaction isolation level repeatable read,read only")
            yield db, j.now(db)
        if write:
            with engine.begin() as c:
                j.confirm(DB(c))

    Session = Annotated[tuple[DB, datetime], Depends(tx, scope="function")]

    @router.get("/proposals", response_model=list[v.Proposal])
    def proposals(session: Session, offset: Annotated[int, Query(ge=0)] = 0):
        db, at = session
        return [
            j.state(db, c, at)
            for c in db.all(
                "select * from proposal order by at desc,rev desc,id limit 100 offset :n", n=offset
            )
        ]

    @router.get("/paper", response_model=v.Desk)
    def desk(session: Session):
        db, at = session
        return dict(
            now=at,
            enabled=enabled,
            policy=POLICY,
            datasets=db.all(
                "select id,stream,rev,at,digest,info-'months' info from dataset order by stamp desc"
            ),
            holdings=db.all("""select h.*,d.body,d.fictional,d.digest,v.confirmed from holding h join draft d using(id)
                join paper_visibility v on v.stamp=h.stamp order by h.stamp desc"""),
            trials=[detail(db, r["id"]) for r in db.all("select id from trial order by at desc")],
            proposals=proposals(session),
        )

    @router.get("/examples/{kind}")
    def examples(kind: Literal["snapshot", "history"], session: Session):
        obj = example_snapshot(session[1]) if kind == "snapshot" else example(True)
        body = obj.model_dump(mode="json")
        if kind == "snapshot":
            body["portfolio"] = "Example"
        return JSONResponse(
            body, headers={"Content-Disposition": f'attachment; filename="{kind}.json"'}
        )

    def staged(session, key, body, fictional, resource=None):
        db, at = session
        ref = command(
            db,
            key,
            "practice" if fictional else "snapshot",
            resource if fictional else body.model_dump(),
            lambda: j.preview(db, at, body, fictional),
        )
        return db.one(
            """select d.*,(select p.body from draft p join holding h using(id)
               where h.portfolio=d.portfolio and h.rev=d.prior) previous from draft d where d.id=:i""",
            i=ref["id"],
        )

    @router.post("/portfolio-imports", response_model=v.Draft)
    def upload(body: Snapshot, key: Key, session: Session):
        return staged(session, key, body, False)

    @router.post("/practice", response_model=v.Draft)
    def practice(key: Key, session: Session, dataset: UUID | None = None, pending: bool = False):
        db, at = session
        snap = example_snapshot(at)
        if pending:
            j.require(not dataset, "Choose cash or a pending rotation", 422)
            snap.portfolio = "Practice-pending"
            snap.pending = [Pending(asset="CHIPS", value=Decimal(-1000))]
        if dataset:
            data = j.dataset(db, dataset)
            snap.portfolio = "Practice-" + str(dataset)[:8]
            snap.universe = tuple(data["info"]["universe"])
            snap.available = snap.total or snap.available
            snap.positions = []
        snap.source_revision = "v" + str(j.head(db, snap.portfolio).get("rev", 0) + 1)
        return staged(session, key, snap, True, [dataset, pending])

    @router.post("/portfolio-imports/{id}/confirm", response_model=v.Ref)
    def confirm(id: UUID, key: Key, match: Match, session: Session):
        return command(
            session[0], key, "confirm", [id, match], lambda: j.commit(*session, id, match)
        )

    # Upload validation and private storage precede the short writer transaction.
    def ingest(history, key, route):
        j.require(enabled, "Paper work paused")
        try:
            payload = package(storage, history)
        except ValueError as exc:
            raise j.Conflict("Cannot reconstruct the return series", 422) from exc
        with engine.begin() as c:
            db = DB(c)
            db.lock()
            db.run(
                "update workspace set paper_time=paper_time+interval '1 microsecond' where paper_time is not null"
            )
            result = command(db, key, route, payload[1], lambda: j.collect(db, j.now(db), payload))
        with engine.begin() as c:
            j.confirm(DB(c))
        return result

    @router.post("/datasets", response_model=v.Ref)
    def upload_history(body: History, key: Key):
        return ingest(body, key, "dataset")

    @router.post("/datasets/example", response_model=v.Ref)
    def generated(key: Key):
        return ingest(example(True), key, "example")

    @router.post("/experiments", response_model=v.Ref, status_code=202)
    def register(body: Trial, key: Key, session: Session):
        return command(
            session[0], key, "trial", body.model_dump(), lambda: j.register(*session, body)
        )

    @router.get("/experiments/{id}", response_model=v.Experiment)
    def experiment(id: UUID, session: Session):
        return detail(session[0], id)

    def promotion_proof(id: UUID, body: Transition, key: Key):
        # Replay outside the serialized writer. Bind the proof to the exact
        # result and summary selected again under lock by transition().
        from .jobs import verify_run

        if body.stage not in ("shadow", "paper"):
            return set()
        with engine.connect() as conn:
            db = DB(conn)
            if db.one("select key from command where key=:k", k=key):
                return set()
            rows = db.all(
                """select distinct on (r.forward) p.run,p.digest,p.summary
                from paper_run r join paper_result p on p.run=r.id
                where r.trial=:i and (not r.forward or :paper)
                order by r.forward, r.at desc""",
                i=id,
                paper=body.stage == "paper",
            )
        for row in rows:
            verify_run(engine, storage, row["run"])
        return {j.evidence_key(row) for row in rows}

    @router.post("/experiments/{id}/stage", response_model=v.Ref)
    def transition(
        id: UUID,
        body: Transition,
        key: Key,
        match: Match,
        verified: Annotated[set, Depends(promotion_proof)],
        session: Session,
    ):
        return command(
            session[0],
            key,
            "stage",
            [id, match, body.model_dump()],
            lambda: j.transition(*session, id, match, body, verified),
        )

    @router.post("/proposals/{id}/preview", response_model=v.Plan)
    def resize(id: UUID, body: Review, match: Match, session: Session):
        return clean(j.decide(*session, id, match, body, True))

    @router.post("/proposals/{id}/decisions", response_model=v.Ref)
    def decide(id: UUID, body: Review, key: Key, match: Match, session: Session):
        return command(
            session[0],
            key,
            "decision",
            [id, match, body.model_dump()],
            lambda: j.decide(*session, id, match, body),
        )

    @router.get("/runs/{id}", response_model=v.Results)
    def results(id: UUID):
        from .jobs import read_result

        return read_result(engine, storage, id)

    @router.post("/runs/{id}/replay")
    def replay(id: UUID):
        from .jobs import verify_run

        return verify_run(engine, storage, id)

    app.include_router(router)
