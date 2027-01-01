import argparse
import json
from typing import get_args
from uuid import uuid4

from ..core import Settings, database, encode
from ..integrations.policy import Denied, need
from . import service as svc
from .registry import Rule
from .routes import Mutation, catalog, execute


def demo(engine, s):
    with svc.read(engine, s) as db:
        snapshot = catalog(db).snapshots[0]
        count = db.one("select count(*) n from provider_attempt")
    configs: list[dict] = [dict(search=True), dict(family="trend"), dict(mode="observed"), {}]
    for config in configs:
        rule = Rule.model_validate(dict(config, snapshot=snapshot))
        v = svc.preview(engine, s, rule)
        ident = v["id"]
        svc.change(engine, s, uuid4().hex, str(v["version"]), "confirm", ident, rule)
        svc.tick(engine, s, ident, "1", uuid4().hex)
        with svc.read(engine, s) as db:
            r = svc.get(db, ident)
            need(
                count == db.one("select count(*) n from provider_attempt"), "Unexpected reservation"
            )
            a = r["summary"]
            print(
                encode(
                    dict(
                        config=config,
                        id=ident,
                        artifact=r["result"],
                        **{
                            k: a.get(k)
                            for k in (
                                "verdict",
                                "winner",
                                "excess_pp",
                                "test",
                                "path_days",
                                "economic",
                            )
                        },
                    )
                ),
                flush=True,
            )
            paths = svc.artifact(s, r)["paths"]
            if rule.family in paths:
                first = next((t for t in paths[rule.family]["trace"] if t.get("fills")), None)
                if first:
                    print(encode({k: first[k] for k in ("day", "weights", "due", "fills")}))
    print("New provider reservations 0")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "action",
        choices=[
            "demo",
            "verify",
            "preview",
            "list",
            *get_args(Mutation.model_fields["action"].annotation),
        ],
    )
    parser.add_argument("--id")
    parser.add_argument("--version")
    parser.add_argument("--rule")
    parser.add_argument("--reason", default="")
    parser.add_argument("--key")
    a = parser.parse_args()
    s = Settings.load()
    need(not s.hosted and s.mode in ("test", "demo"), "Local only")
    engine = database(s)
    if a.action == "demo":
        return demo(engine, s)
    if a.action in ("list", "verify"):
        with svc.read(engine, s) as db:
            print(
                encode(catalog(db).model_dump() if a.action == "list" else svc.verify(db, s, a.id))
            )
        return
    rule = Rule.model_validate(json.loads(a.rule)) if a.rule else None
    if a.action == "preview":
        need(rule, "Specify --rule")
        print(encode(svc.preview(engine, s, rule)))
    else:
        need(a.id and a.version, "Specify --id and --version")
        print(
            encode(
                execute(
                    engine,
                    s,
                    a.key or uuid4().hex,
                    a.version,
                    Mutation(action=a.action, id=a.id, rule=rule, reason=a.reason),
                )
            )
        )


if __name__ == "__main__":
    try:
        main()
    except Denied as exc:
        raise SystemExit(str(exc)) from None
