"""Private fictional companion notes. Recover by matched restore."""

from alembic import op

revision = "011"
down_revision = "010"


def upgrade():
    op.execute("""
    create table analyst_policy(
      singleton boolean primary key check(singleton), rights jsonb not null,
      proof timestamptz not null default clock_timestamp(), version text not null default 'fixture/1');
    insert into analyst_policy(singleton,rights) values(true,
      '{"store": true,"process": true,"display": true,"model": true,"export": false,"expires":"2100-01-01T00:00:00+00:00"}');
    create table analyst_job(
      id serial primary key, revision int not null, inputs text not null, preview text unique not null,
      mode text not null check(mode in ('off','recorded','reject')),
      state text not null check(state in ('queued','running','published','cancelled')),
      fence int not null default 0, lease timestamptz,
      created timestamptz not null default clock_timestamp(),
      check((state='running')=(lease is not null)));
    create table analyst_command(key text primary key, request text not null, job int references analyst_job not null);
    create table analyst_attempt(
      key text primary key references extraction_reservation, job int unique references analyst_job,
      content text unique not null, decision jsonb not null, checksum text not null);
    create table analyst_receipt(
      key text references analyst_attempt, stage text check(stage in ('reserved','settled')),
      recorded timestamptz not null default clock_timestamp(), decision jsonb not null,
      checksum text not null, primary key(key,stage));
    create function record_analyst_attempt() returns trigger language plpgsql as $$
    begin
      insert into analyst_receipt(key,stage,decision,checksum)
        values(new.key,case when tg_op='INSERT' then 'reserved' else 'settled' end,
               new.decision,new.checksum);
      return new;
    end $$;
    create trigger retain_analyst_attempt after insert or update on analyst_attempt
       for each row execute function record_analyst_attempt();
    create table analyst_note(job int primary key references analyst_job, body jsonb not null,
      checksum text unique not null, check(octet_length(body::text)<=131072));
    """)
    for name in ("job", "attempt", "command", "note", "receipt"):
        op.execute(f"""create trigger isolate_analyst_{name} before insert or update on analyst_{name}
          for each row execute function isolated_write()""")
