from typing import Literal

from fastapi import APIRouter, Query, Response

from ..core import DB, clean, digest
from ..paper.journal import found, match, require
from . import activity, examples, sandbox, screen
from . import views as v
from .history import append, confirm, events, head, now


def records(db, kind):
    return [dict(r, body=r["body"]["output"]) for r in reversed(events(db, kind))]


def index(db, kind):
    return {r["name"]: r for r in events(db, kind)}


def mount(app, engine, s):
    from ..http import Key, Match, command

    require(s.mode in ("demo", "test") and not s.hosted, "Isolated workspace required")
    router = APIRouter(prefix="/v1")

    def read(query):
        with engine.begin() as c:
            db = DB(c)
            db.run("set transaction isolation level repeatable read,read only")
            db.check(s)
            return clean(query(db))

    def write(key, path, body, mutate, prepare=None):
        # Return the original result even when the ledger advanced after a lost response.
        def initial(db):
            existing = db.one("select * from command where key=:k", k=key)
            if existing:
                require(existing["digest"] == digest([path, body]), "Request key already used")
                return existing, None
            require(head(db, "coverage", "suppliers"), "Start the isolated investigation demo")
            return {}, prepare(db) if prepare else None

        existing, prepared = read(initial)
        if existing:
            return existing["result"]
        with engine.begin() as c:
            db = DB(c)
            db.lock()
            db.check(s)
            db.run(
                "update workspace set review_time=review_time+interval '1 microsecond' where review_time is not null"
            )
            result = command(db, key, path, body, lambda: mutate(db, prepared))
        confirm(engine)
        return result

    def differences(db):
        return sandbox.reconcile(sandbox.history(db, sandbox.SESSION))

    @router.get("/review", response_model=v.ReviewDesk)
    def overview():
        return read(
            lambda db: dict(
                now=now(db),
                enabled=bool(head(db, "coverage", "suppliers")),
                investigations=records(db, "investigate"),
                screens=records(db, "screen"),
                choices=index(db, "choice"),
                issues=records(db, "weekly"),
                notes=index(db, "note"),
                books=list(index(db, "book").values()),
                sandbox=differences(db),
                policy=dict(
                    mode="Off",
                    fallback="Deterministic",
                    checked=db.one(
                        "select body from review_event where kind='quota' order by seq desc"
                    ).get("body"),
                    reservations=db.one("select count(*) n from extraction_reservation")["n"],
                ),
            )
        )

    @router.get("/investigations", response_model=list[v.Record[v.Finding]])
    def investigations():
        return read(lambda db: records(db, "investigate"))

    @router.get("/screens", response_model=list[v.Record[v.Screen]])
    def screens():
        return read(lambda db: records(db, "screen"))

    @router.get("/weekly", response_model=list[v.Record[v.Weekly]])
    def issues():
        return read(lambda db: records(db, "weekly"))

    @router.get("/review/records/{ref}")
    def proof(ref: str):
        def fetch(db):
            row = found(db.one("select * from review_event where digest=:d", d=ref))
            require(
                row["kind"]
                in (
                    "weekly",
                    "investigate",
                    "screen",
                    "prediction",
                    "label",
                    "coverage",
                    "universe",
                ),
                "Unknown reference",
                404,
            )
            return row

        return read(fetch)

    @router.post("/weekly/{name}/note")
    def note(name: str, body: v.Note, key: Key, expected: Match):
        def save(db, _):
            found(head(db, "weekly", name))
            match(head(db, "note", name).get("rev", 0), expected)
            return append(db, "note", name, body.model_dump())

        return write(key, "note", [name, expected, body.model_dump()], save)

    @router.post("/screens/{name}/{ident}")
    def choose(name: str, ident: str, body: v.Choice, key: Key, expected: Match):
        return write(
            key,
            "choice",
            [name, ident, expected, body.model_dump()],
            lambda db, _: screen.choose(db, name, ident, expected, body.action, body.reason),
        )

    @router.get("/paper-differences")
    def paper_differences():
        return read(differences)

    @router.get("/fills/examples/{kind}")
    def sample(kind: Literal["complete", "missing", "correction", "restore"]):
        read(lambda db: now(db))
        return Response(
            examples.example(kind),
            media_type="text/csv",
            headers={"Content-Disposition": f'attachment; filename="{kind}.csv"'},
        )

    @router.post("/fills/imports", response_model=v.Batch)
    def preview(body: activity.Upload, key: Key):
        def create(db, result):
            row = activity.stage(db, result)
            return dict(id=row["name"], **result)

        parsed = activity.parse(body.csv_text)
        return write(
            key, "fills", digest(body.csv_text), create, lambda db: activity.preview(db, *parsed)
        )

    @router.post("/fills/imports/{ident}/confirm", response_model=v.Record[v.Book])
    def commit(ident: str, key: Key, expected: Match):
        return write(
            key,
            "confirm-fills",
            [ident, expected],
            lambda db, _: activity.commit(db, ident, expected),
        )

    @router.post("/portfolios/{id}/matches", response_model=v.Record[v.Book])
    def allocate(id: str, body: v.Link, key: Key, expected: Match):
        return write(
            key,
            "allocate",
            [id, expected, body.model_dump()],
            lambda db, after: activity.save_links(db, id, expected, after),
            lambda db: activity.allocate(db, id, body.event, body.proposal, expected),
        )

    @router.get("/portfolios/{id}/attribution", response_model=list[v.Record[v.Book]])
    def attribution(id: str, rev: int | None = Query(None, ge=1)):
        return read(
            lambda db: found(
                [
                    r
                    for r in reversed(events(db, "book"))
                    if r["name"] == id and (rev is None or r["rev"] == rev)
                ]
            )
        )

    app.include_router(router)
