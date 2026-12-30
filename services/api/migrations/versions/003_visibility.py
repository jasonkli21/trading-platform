"""Bound connected knowledge time by a successful read after commit."""

from alembic import op

revision = "003"
down_revision = "002"


def upgrade():
    op.execute("""
      create table availability (
        written timestamptz primary key,
        confirmed timestamptz check (confirmed >= written)
      );
      create index awaiting_confirmation on availability(written) where confirmed is null;
      create index uncertain_interval on availability using gist(tstzrange(written,confirmed));
      create function mark_write() returns trigger language plpgsql as $$
      begin
        if (select mode='connected' from workspace) then
          insert into availability(written) values (
            (to_jsonb(new)->>tg_argv[0])::timestamptz
          ) on conflict do nothing;
        end if;
        return new;
      end $$;
    """)
    for table in ("version", "evidence", "poll", "thesis", "report"):
        field = {"evidence": "recorded", "report": "created"}.get(table, "at")
        op.execute(f"""create trigger mark_{table} after insert on {table}
                     for each row execute function mark_write('{field}')""")
