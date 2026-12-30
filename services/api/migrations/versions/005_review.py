"""Dated local review journals. Visibility and lease state are separate from history."""

from alembic import op

revision = "005"
down_revision = "004"


def upgrade():
    op.execute("""
    alter table workspace add column review_time timestamptz;
    create table review_visibility(
      seq bigint generated always as identity primary key, written timestamptz not null,
      confirmed timestamptz check (confirmed >= written)
    );
    create index pending_review on review_visibility(seq) where confirmed is null;
    create table review_event(
      seq bigint primary key references review_visibility, kind text not null, name text not null,
      rev integer not null check(rev>0), at timestamptz not null, body jsonb not null,
      digest text not null unique, unique(kind,name,rev)
    );
    create index review_window on review_event(kind,at,seq);
    create table extraction_reservation(
      key text primary key, investigation text not null, provider text not null,
      account text not null, model text not null, at timestamptz not null,
      maximum jsonb not null, consumed jsonb, status text not null, retry_at timestamptz
    );
    create index quota_window on extraction_reservation(at);
    create table sandbox_event(
      session text not null, seq integer not null, at timestamptz not null,
      identity text not null, body jsonb not null, digest text not null,
      primary key(session,seq), unique(session,identity)
    );
    create function isolated_write() returns trigger language plpgsql as $$
    begin
      if not exists(select 1 from workspace where mode in ('test','demo') for share)
        then raise exception 'Isolated workspace required'; end if;
      return new;
    end $$;
    create trigger isolated_jobs before insert or update on work for each row
      when (new.kind in ('investigate','screen','weekly','paper'))
      execute function isolated_write();
    """)
    for table in (
        "review_event",
        "review_visibility",
        "sandbox_event",
        "extraction_reservation",
        "paper_result",
        "proposal",
        "decision",
        "stage",
        "dataset",
        "trial",
        "draft",
        "holding",
        "paper_run",
    ):
        op.execute(f"""create trigger isolate_{table} before insert or update on {table}
                       for each row execute function isolated_write()""")
