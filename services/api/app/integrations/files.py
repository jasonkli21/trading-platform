"""Private daily bars v1. All economic decimals arrive as strings."""

import csv
import hashlib
import io
import os
import re
import stat
from datetime import date, datetime
from decimal import Decimal
from pathlib import Path

import pyarrow as pa
import pyarrow.parquet as pq
from pydantic import ValidationError

from ..core import DB, digest, encode
from ..paper import journal
from ..paper.inputs import History
from ..paper.routes import package
from ..storage import store
from .gateway import LIMIT, decode
from .policy import Denied, guard, local_proof, need

COLUMNS = ["day", "asset", "open", "close", "known"]
MAX_ROWS = 12600


def private(path: Path):
    need(
        not path.is_symlink()
        and stat.S_ISREG(path.stat().st_mode)
        and path.stat().st_size <= LIMIT,
        "Use a regular local file up to 4 MiB",
    )
    with path.open("rb") as f:
        raw = f.read(LIMIT + 1)
    need(len(raw) <= LIMIT, "File too large")
    return raw


def records(raw, fmt):
    if fmt == "csv":
        rows = csv.reader(io.StringIO(raw.decode("utf-8-sig"), newline=""), strict=True)
        columns = next(rows)
        need(sorted(columns) in (sorted(COLUMNS), sorted(COLUMNS[:-1])), "Unexpected columns")
        for row in rows:
            yield dict(zip(columns, row, strict=True))
    elif fmt == "json":
        data = decode(raw)
        need(type(data) is list, "Expected a JSON row array")
        yield from data
    else:
        need(fmt == "parquet" and raw[:4] == raw[-4:] == b"PAR1", "Invalid format")
        size = int.from_bytes(raw[-8:-4], "little")
        need(0 < size <= min(len(raw) - 12, 131072), "Metadata limit")
        with pq.ParquetFile(
            pa.BufferReader(raw),
            arrow_extensions_enabled=False,
            thrift_string_size_limit=131072,
            thrift_container_size_limit=16384,
            page_checksum_verification=True,
        ) as f:
            meta = f.metadata
            need(
                meta.num_rows <= MAX_ROWS
                and meta.num_row_groups <= 64
                and meta.num_columns in (4, 5),
                "Table limit",
            )
            schema = f.schema_arrow
            need(
                sorted(schema.names) in (sorted(COLUMNS), sorted(COLUMNS[:-1]))
                and all(pa.types.is_string(field.type) and not field.metadata for field in schema),
                "Only flat text columns",
            )
            total = 0
            for i in range(meta.num_row_groups):
                for j in range(meta.num_columns):
                    column = meta.row_group(i).column(j)
                    need(
                        not column.file_path and 0 <= column.total_uncompressed_size <= LIMIT,
                        "Unsupported column",
                    )
                    total += column.total_uncompressed_size
            need(total <= LIMIT, "Decoded size limit")
            decoded = 0
            for batch in f.iter_batches(batch_size=16, use_threads=False):
                decoded += batch.nbytes
                need(decoded <= LIMIT, "Batch limit")
                yield from batch.to_pylist()


def normalize(manifest, raw, fmt):
    need(max(len(manifest), len(raw)) <= LIMIT and len(manifest) <= 131072, "File limit")
    index = 0
    try:
        m = decode(manifest)
        need(
            type(m) is dict
            and type(m.get("version")) is int
            and m.pop("version") == 1
            and m["basis"] == "raw-actions"
            and type(m["revision"]) is int
            and type(m["lag_minutes"]) is int
            and "bars" not in m,
            "Expected raw-actions manifest v1",
        )
        assets = m["universe"]
        need(
            isinstance(assets, list) and len(set(assets)) == len(assets) == 3,
            "Expected ordered triple",
        )
        for action in m["actions"]:
            for field in ("day", "payment", "original"):
                if action.get(field) is not None:
                    need(
                        str(date.fromisoformat(action[field])) == action[field],
                        "Invalid action date",
                    )
            need(
                isinstance(action["value"], str)
                and re.fullmatch(r"-?[0-9]{1,12}(?:\.[0-9]{1,8})?", action["value"]),
                "Invalid action amount",
            )
        grouped: dict = {}
        for index, row in enumerate(records(raw, fmt), 1):
            need(index <= MAX_ROWS, "Row limit")
            need(
                type(row) is dict
                and set(row) in (set(COLUMNS), set(COLUMNS[:-1]))
                and all(type(v) is str and len(v) <= 64 for v in row.values()),
                "Expected exact text columns",
            )
            d = row["day"]
            need(str(date.fromisoformat(d)) == d, "Invalid date")
            entries = grouped.setdefault(d, {})
            name = row["asset"]
            need(name in assets and name not in entries, "Unknown or duplicate instrument")
            for k in ("open", "close"):
                need(
                    re.fullmatch(r"[0-9]{1,8}(?:\.[0-9]{1,8})?", row[k])
                    and 0 < Decimal(row[k]) <= 10000000,
                    "Invalid decimal price",
                )
                row[k] = format(Decimal(row[k]).normalize(), "f")
            if row.get("known"):
                known = datetime.fromisoformat(row["known"])
                need(known.tzinfo, "Missing knowledge timezone")
            entries[name] = row
        bars = []
        for d, group in sorted(grouped.items()):
            need(len(group) == 3, "Incomplete session")
            knowns = {v.get("known") or None for v in group.values()}
            need(len(knowns) == 1, "Supply a common session knowledge time")
            bars.append(
                dict(
                    day=d,
                    known=knowns.pop(),
                    **{k: [group[a][k] for a in assets] for k in ("open", "close")},
                )
            )
        need(
            bars
            and bars[0]["day"] == m.pop("start", None)
            and bars[-1]["day"] == m.pop("end", None),
            "Coverage differs from declared start or end",
        )
        need(
            m["vintage"] != "observed" or len(bars) == 1,
            "Observed baseline must be a single session",
        )
        return History.model_validate(dict(m, bars=bars))
    except Denied as exc:
        raise Denied(f"Row {index} · {exc}") from None
    except ValidationError:
        raise Denied(
            "History rejected · check sessions, actions, lag and knowledge times"
        ) from None
    except Exception:
        raise Denied(f"Malformed input near row {index}") from None


def allowed(s):
    guard(s, local_proof("files"), "private", "")
    need(s.env.get("PAPER") != "off" and os.getenv("PAPER") != "off", "Paper work paused")


def intake(engine, s, manifest, raw, fmt, confirm=None):
    allowed(s)
    h = normalize(manifest, raw, fmt)
    key = digest(h.model_dump())
    source = hashlib.sha256(raw).hexdigest()
    meta = hashlib.sha256(manifest).hexdigest()
    with engine.connect() as c:
        db = DB(c)
        db.check(s)
        if s.role == "history-demo":
            from ..history.intake import guard as history_guard

            history_guard(db, s)
        prior = journal.latest(db, h.stream)
        head = prior.get("digest")
        token = digest([fmt, source, meta, key, head])
        preview = dict(
            format=fmt,
            bytes_digest=source,
            dataset_digest=key,
            preview=token,
            head=head,
            coverage=h.info(),
            gaps=[],
        )
        if confirm:
            found = db.one(
                """select f.dataset from provider_file f join dataset d on d.id=f.dataset
                    where preview=:t and bytes_digest=:b and manifest=:m and format=:f and d.digest=:k""",
                t=confirm,
                b=source,
                m=meta,
                f=fmt,
                k=key,
            )
            if found:
                return found
            need(confirm == token, "Stale preview")
        need(head == key or h.revision == prior.get("rev", 0) + 1, "Revision conflict")
        if prior and head != key:
            from ..core import clean

            info = clean(preview["coverage"])
            need(
                all(
                    info[k] == prior["info"][k]
                    for k in ("universe", "source", "vintage", "basis", "lag_minutes", "start")
                )
                and info["end"] >= prior["info"]["end"],
                "Conflicting history identity or shortened coverage",
            )
        need(preview["coverage"]["last_ready"] <= journal.now(db), "Unpublished session")
        if not confirm:
            return preview
    prepared = package(store(s), h)
    need(prepared[1] == key, "Digest mismatch")
    with engine.begin() as c:
        db = DB(c)
        db.lock()
        db.check(s)
        if s.role == "history-demo":
            from ..history.intake import guard as history_guard

            history_guard(db, s)
        allowed(s)
        current = journal.latest(db, h.stream).get("digest")
        need(current in (head, key), "Stale preview")
        ident = journal.collect(db, journal.now(db), prepared)["id"]
        db.run(
            """insert into provider_file(preview,dataset,format,bytes_digest,manifest)
             values(:t,:i,:f,:b,:m) on conflict do nothing""",
            t=token,
            i=ident,
            f=fmt,
            b=source,
            m=meta,
        )
    with engine.begin() as c:
        journal.confirm(DB(c))
    return dict(dataset=ident)


def examples(bad=False, revision=1):
    assets = ["LAB0", "FABX", "LAB1"]
    manifest = dict(
        version=1,
        stream="LocalDaily",
        revision=revision,
        source="Fictional tape",
        universe=assets,
        currency="USD",
        vintage="synthetic",
        basis="raw-actions",
        lag_minutes=90,
        start="2026-08-03",
        end="2026-08-05",
        actions=[],
    )
    rows = [
        dict(day="2026-08-0" + str(d), asset=a, open="100", close=str(100 + d), known="")
        for d in (3, 4, 5)
        for a in assets
    ]
    if bad:
        rows[-1]["close"] = "NaN"
    out = io.StringIO()
    writer = csv.DictWriter(out, fieldnames=COLUMNS)
    writer.writeheader()
    writer.writerows(rows)
    buf = io.BytesIO()
    pq.write_table(pa.Table.from_pylist(rows), buf)
    return encode(manifest).encode(), dict(
        csv=out.getvalue().encode(), json=encode(rows[::-1]).encode(), parquet=buf.getvalue()
    )
