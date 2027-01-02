from contextlib import asynccontextmanager
from typing import Annotated
from uuid import UUID, uuid4

from fastapi import Depends, FastAPI, Header, HTTPException, Query, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles
from pydantic import AwareDatetime
from starlette.concurrency import run_in_threadpool

from . import views as v
from .auth import authorize
from .config import PREF, Preferences, Question, Watchlist, latest, prefs, save, versions
from .core import DB, ROOT, Settings, clean, clock, database, digest, encode, utc
from .delivery import mailer, queue_mail, recipient
from .health import coverage
from .providers import Live
from .research import apply_expiry, investigate
from .storage import store
from .worker import Worker, unhealthy, watchdog

Key = Annotated[str, Header(alias="Idempotency-Key", pattern="^[a-zA-Z0-9_-]{1,128}$")]
Match = Annotated[str, Header(alias="If-Match")]


def fail(code, reason, message):
    raise HTTPException(code, detail={"reason": reason, "message": message})


def found(row, kind=None):
    if not row or (kind and row.get("kind") != kind):
        fail(404, "missing", "Resource unavailable")
    return row


def conditional(rev, match):
    if match not in (str(rev), f'"{rev}"'):
        fail(412, "version", "Changed elsewhere. Refresh before editing.")


def command(db, key, route, body, create):
    signature = digest([route, body])
    row = db.one("select * from command where key=:k", k=key)
    if row:
        if signature != row["digest"]:
            fail(409, "conflict", "Request key already used")
        return row["result"]
    if (
        route == "decision"
        and db.one("select to_regclass('recommendation') as relation")["relation"]
        and db.one(
            """select 1 from proposal p join proposal q
                 on (q.trial,q.session)=(p.trial,p.session)
                 join recommendation r on r.proposal=q.id where p.id=:id limit 1""",
            id=body[0],
        )
    ):
        # The legacy writer already holds the workspace lock, which also fences publication.
        fail(412, "publication", "Open the current explanation for this paper decision.")
    result = clean(create())
    db.run(
        "insert into command values(:k,:r,:h,cast(:j as jsonb))",
        k=key,
        r=route,
        h=signature,
        j=encode(result),
    )
    return result


def create_app(s: Settings):
    if s.role not in ("api", "worker", "watchdog"):
        raise RuntimeError("Unknown HTTP role")
    engine = database(s)

    @asynccontextmanager
    async def lifespan(app):
        app.state.now = clock(engine, s)
        yield
        engine.dispose()

    app = FastAPI(
        title="Trading Research",
        version="1",
        lifespan=lifespan,
        docs_url=None,
        redoc_url=None,
        openapi_url=None,
    )

    def isolated():
        with engine.connect() as c:
            db = DB(c)
            if db.one("select mode from workspace").get("mode") != s.mode:
                return None
            if not db.one("select to_regclass('strategy_scope') t")["t"]:
                return "legacy"
            return digest(["dashboard", db.one("select owner from strategy_scope")["owner"]])[:24]

    @app.middleware("http")
    async def private(r: Request, call_next):
        if not await run_in_threadpool(authorize, r, s):
            return JSONResponse({"reason": "unauthorized"}, 403)
        scope = None
        if s.mode in ("demo", "test") and r.url.path.startswith("/v1/"):
            scope = await run_in_threadpool(isolated)
            if not scope or r.headers.get("x-workspace", scope) != scope:
                return JSONResponse(
                    {"reason": "workspace"}, 403, headers={"Cache-Control": "no-store"}
                )
        elif r.headers.get("x-workspace"):
            return JSONResponse({"reason": "workspace"}, 403, headers={"Cache-Control": "no-store"})
        if r.method not in ("GET", "HEAD") and s.role == "api":
            origin = s.env["ORIGIN"] if s.hosted else "http://" + r.headers["host"]
            if r.headers.get("origin", origin) != origin or r.headers.get("x-research") != "1":
                return JSONResponse({"reason": "origin"}, 403)
        if r.method == "POST" and r.url.path.startswith("/v1/"):
            length = r.headers.get("content-length", "")
            if not length.isdigit() or len(length) > 9 or int(length) > 4 * 1024 * 1024:
                return JSONResponse({"detail": {"message": "Use a JSON body up to 4 MiB"}}, 413)
        response = await call_next(r)
        if scope:
            response.headers["X-Workspace"] = scope
        response.headers.update(
            {
                "Cache-Control": "no-store",
                "Referrer-Policy": "no-referrer",
                "X-Content-Type-Options": "nosniff",
                "Content-Security-Policy": "default-src 'self'; object-src 'none'; base-uri 'none'; frame-ancestors 'none'",
            }
        )
        return response

    @app.exception_handler(RequestValidationError)
    async def invalid(r, exc):
        err = exc.errors()[0]
        return JSONResponse(
            {
                "detail": {
                    "reason": "invalid",
                    "message": " · ".join(map(str, err["loc"][1:])) + " " + err["msg"],
                }
            },
            422,
        )

    if s.role != "api":
        if not s.hosted:
            raise RuntimeError("Use local CLI for worker")

        @app.post("/internal/" + s.role)
        def tick():
            if s.role == "worker":
                Worker(
                    engine,
                    app.state.now,
                    store(s),
                    Live(engine, s),
                    mailer(s),
                    s.env.get("REPORTS") != "off",
                ).tick()
                return {"ok": True}
            with engine.begin() as c:
                metrics = watchdog(DB(c), app.state.now())
            print(encode(metrics), flush=True)
            return JSONResponse(
                clean(metrics),
                503 if unhealthy(metrics) else 200,
            )

        return app

    from .integrations.status import Status, doctor

    @app.get("/v1/providers", response_model=list[Status])
    def providers():
        with engine.connect() as c:
            db = DB(c)
            db.run("set transaction isolation level repeatable read,read only")
            return doctor(s, db)

    def tx(request: Request):
        with engine.begin() as c:
            db = DB(c)
            if request.method == "GET":
                db.run("set transaction isolation level repeatable read,read only")
            else:
                db.lock()
            at = app.state.now() if s.mode == "connected" else db.check(s)["simulated"] or utc()
            if request.method != "GET" and s.mode != "connected":
                at = (
                    db.one(
                        "update workspace set simulated=simulated+interval '1 microsecond' returning simulated"
                    )["simulated"]
                    or at
                )
            if s.mode in ("demo", "test"):
                # Owner edits share the later local boundary. The daily worker retains its own clock.
                review_time = db.check(s)["review_time"]
                if review_time and request.method != "GET":
                    review_time = db.one(
                        "update workspace set review_time=review_time+interval '1 microsecond' returning review_time"
                    )["review_time"]
                if review_time:
                    at = max(at, review_time)
            yield db, at
        if request.method != "GET" and s.mode == "connected":
            with engine.begin() as conn:
                DB(conn).confirm()

    Session = Annotated[tuple, Depends(tx, scope="function")]

    @app.get("/v1/today", response_model=v.Today)
    def today(session: Session):
        db, at = session
        claims = db.all(
            """select distinct on(question) t.*,exists(select 1 from dependency d join evidence e on e.predecessor=d.input
          where d.claim=t.id and e.recorded<=:at) superseded from thesis t where at<=:at order by question,seq desc""",
            at=at,
        )
        for claim in claims:
            apply_expiry(claim["body"], at)
        return clean(
            dict(
                now=at,
                mode=s.mode,
                capture=not s.hosted,
                channel_available=not s.hosted or s.env.get("EMAIL_ENABLED") == "1",
                preferences=prefs(db, at),
                questions=versions(db, "question", at),
                watchlists=versions(db, "watchlist", at),
                claims=claims,
                reports=db.all("""select id,cutoff,manifest->>'known' known,artifact->>'status' status,artifact->'run'->>'session' session,
          exists(select 1 from correction where report_id=r.id) corrected from report r order by cutoff desc limit 365"""),
                coverage=list(coverage(db, at)),
                inbox=db.all("select * from inbox order by at desc limit 50"),
                jobs=db.all("""select kind,key,state,reason,due,attempts from work where state in ('failed','uncertain')
          or (state<>'done' and kind='report') or (state='ready' and reason is not null) order by created desc limit 30"""),
                heartbeat=db.check(s)["heartbeat"],
            )
        )

    @app.get("/v1/coverage", response_model=list[v.Health])
    def health(session: Session):
        return clean(list(coverage(*session)))

    @app.get("/v1/incidents")
    def history(session: Session):
        return session[0].all("select * from incident order by opened desc limit 100")

    @app.get("/v1/deliveries")
    def deliveries(session: Session):
        return session[
            0
        ].all("""select d.key,d.created,d.status,a.num,a.at,a.status attempt,a.capture
        from delivery d left join attempt a using(key) order by d.created desc,a.num desc limit 100""")

    @app.get("/v1/preferences", response_model=v.Version[Preferences])
    def preferences(session: Session):
        return prefs(*session)

    @app.put("/v1/preferences", response_model=v.Version[Preferences])
    def update_preferences(body: Preferences, match: Match, session: Session):
        db, at = session
        old = prefs(db, at)
        conditional(old["rev"], match)
        if body.email and s.hosted and s.env.get("EMAIL_ENABLED") != "1":
            fail(409, "channel", "Email is not configured")
        return save(
            db, at, "preferences", body, PREF, old["rev"], recipient(s) if body.email else None
        )

    @app.post("/v1/notifications/test", status_code=202)
    def test_channel(key: Key, session: Session):
        db, at = session
        if s.hosted and s.env.get("EMAIL_ENABLED") != "1":
            fail(409, "channel", "Email is not configured")

        def send():
            ref = "test:" + str(uuid4())
            queue_mail(db, at, ref, recipient(s))
            return {"key": ref}

        return command(db, key, "test", {}, send)

    def change(session, body, kind, ident=None, match=None):
        db, at = session
        rev = 0
        if ident:
            rev = found(latest(db, ident, at), kind)["rev"]
            conditional(rev, match)
        if kind == "question":
            found(latest(db, body.watchlist, at), "watchlist")
        result = save(db, at, kind, body, ident, rev)
        investigate(db, at)
        return result

    @app.post("/v1/watchlists", response_model=v.Version[Watchlist], status_code=201)
    def add_list(body: Watchlist, key: Key, session: Session):
        return command(
            session[0], key, "list", body.model_dump(), lambda: change(session, body, "watchlist")
        )

    @app.post("/v1/questions", response_model=v.Version[Question], status_code=201)
    def add_question(body: Question, key: Key, session: Session):
        return command(
            session[0],
            key,
            "question",
            body.model_dump(),
            lambda: change(session, body, "question"),
        )

    @app.patch("/v1/watchlists/{id}", response_model=v.Version[Watchlist])
    def edit_list(id: UUID, body: Watchlist, match: Match, session: Session):
        return change(session, body, "watchlist", id, match)

    @app.patch("/v1/questions/{id}", response_model=v.Version[Question])
    def edit_question(id: UUID, body: Question, match: Match, session: Session):
        return change(session, body, "question", id, match)

    @app.get("/v1/watchlists", response_model=list[v.Version[Watchlist]])
    def lists(session: Session):
        return versions(session[0], "watchlist", session[1])

    @app.get("/v1/questions", response_model=list[v.Version[Question]])
    def questions(session: Session):
        return versions(session[0], "question", session[1])

    def revisions(session, id, kind):
        db, at = session
        found(latest(db, id, at), kind)
        return db.all(
            "select * from version where id=:id and at<=:t order by rev desc", id=id, t=at
        )

    @app.get("/v1/watchlists/{id}", response_model=list[v.Version[Watchlist]])
    def list_history(id: UUID, session: Session):
        return revisions(session, id, "watchlist")

    @app.get("/v1/questions/{id}", response_model=list[v.Version[Question]])
    def question_history(id: UUID, session: Session):
        return revisions(session, id, "question")

    @app.get("/v1/questions/{id}/timeline", response_model=list[v.Claim])
    def timeline(
        id: UUID,
        session: Session,
        as_of: AwareDatetime | None = None,
        cursor: Annotated[int, Query(ge=1, le=2**63 - 1)] = 2**63 - 1,
        limit: Annotated[int, Query(ge=1, le=100)] = 30,
    ):
        db, now = session
        at = db.visible_through(min(as_of, now)) if as_of else now
        found(latest(db, id, at), "question")
        return db.all(
            """select t.*,exists(select 1 from dependency d join evidence e on e.predecessor=d.input
          where d.claim=t.id and e.recorded<=:at) superseded from thesis t
          where question=:id and at<=:at and seq<:cursor order by seq desc limit :n""",
            id=id,
            at=at,
            cursor=cursor,
            n=limit,
        )

    @app.get("/v1/evidence/{id}", response_model=v.Evidence)
    def evidence(id: UUID, session: Session):
        db, at = session
        return found(
            db.one(
                """select e.*,array(select id from evidence where predecessor=e.id and recorded<=:at) successors
        from evidence e where id=:i and recorded<=:at""",
                i=id,
                at=at,
            )
        )

    @app.get("/v1/reports", response_model=list[v.ReportLine])
    def reports(session: Session, before: AwareDatetime | None = None):
        db, now = session
        return db.all(
            """select id,cutoff,manifest->>'known' known,artifact->>'status' status,artifact->'run'->>'session' session,
          exists(select 1 from correction where report_id=r.id) corrected from report r
          where cutoff<:t order by cutoff desc limit 100""",
            t=before or now,
        )

    @app.get("/v1/reports/{id}", response_model=v.Report)
    def report(id: UUID, session: Session):
        db, at = session
        r = found(db.one("select * from report where id=:id", id=id))
        r["corrections"] = db.all(
            """select c.*,t.body from correction c left join thesis t on c.claim=t.id
        where report_id=:id order by c.at""",
            id=id,
        )
        return r

    if s.mode in {"demo", "test"} and not s.hosted:
        from .paper.routes import mount
        from .review.routes import mount as mount_review
        from .stream.routes import mount as mount_stream

        mount(app, engine, s)
        mount_review(app, engine, s)
        mount_stream(app, engine, s)
        from .history.routes import mount as mount_history

        mount_history(app, engine, s)
        from .strategies.routes import mount as mount_strategies

        mount_strategies(app, engine, s)
        from .analysts.routes import mount as mount_analysts

        mount_analysts(app, engine, s)
        from .recommendations.routes import mount as mount_recommendations

        mount_recommendations(app, engine, s)
        from .dashboard import mount as mount_dashboard

        mount_dashboard(app, engine, s)
        from .charts import mount as mount_charts

        mount_charts(app, engine, s)

    path = ROOT / "apps/web/dist"
    if path.is_dir():
        app.mount("/", StaticFiles(directory=path, html=True))
    elif s.hosted:
        raise RuntimeError("Missing web build")
    return app
