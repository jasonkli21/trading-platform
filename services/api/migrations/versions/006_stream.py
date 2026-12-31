"""One offline IEX simulation per isolated workspace. Restore 005 for rollback."""

from alembic import op

revision = "006"
down_revision = "005"


def upgrade():
    op.execute("""
    create table stream_control(
      singleton boolean primary key default true check(singleton),
      run uuid not null default gen_random_uuid(),
      mode text not null check(mode in ('interactive','shadow')),
      symbols text[] not null, generation int not null default 1,
      connected boolean not null default false, retry timestamptz, failures int default 0,
      head int not null default 0, projected int not null default 0 check(projected<=head),
      clock timestamptz not null, last_frame timestamptz,
      policy int not null default 0, thesis bigint not null,
      state jsonb not null default '{}', bytes bigint not null default 0
    );
    create table stream_policy(
      rev integer primary key, boundary int not null, at timestamptz default clock_timestamp(),
      spec jsonb not null, digest text not null
    );
    create table stream_input(
      seq integer primary key, generation int not null, policy int references stream_policy,
      received timestamptz not null, written timestamptz default clock_timestamp(),
      body jsonb not null, digest text not null unique
    );
    create table stream_step(
      seq integer primary key references stream_input, visible timestamptz not null,
      decided timestamptz not null default clock_timestamp(),
      result jsonb not null, digest text not null
    );
    create table stream_alert(
      id text primary key, position bigint generated always as identity unique,
      seq integer not null references stream_step,
      episode text not null, revision int not null, previous text unique references stream_alert,
      body jsonb not null, deadline timestamptz not null,
      unique(episode,revision)
    );
    create table stream_intent(
      id text primary key references stream_alert, channel text not null,
      status text not null, reason text, changed timestamptz default clock_timestamp()
    );
    create table stream_attempt(
      n bigint generated always as identity primary key,
      id text not null references stream_intent, at timestamptz default clock_timestamp(),
      status text not null, reason text, context jsonb not null, digest text not null
    );
    create unique index stream_once on stream_attempt(id) where status='accepted';
    create table stream_read(id text references stream_alert,
      action text check(action in ('read','dismissed')), at timestamptz default clock_timestamp(),
      primary key(id,action));
    create table stream_quota(at timestamptz default clock_timestamp(), generation int not null);
    create index stream_quota_time on stream_quota(at);
    create function stream_immutable() returns trigger language plpgsql as $$
    begin raise exception 'Immutable stream history'; end $$;
    """)
    for table in (
        "control",
        "policy",
        "input",
        "step",
        "alert",
        "intent",
        "attempt",
        "read",
        "quota",
    ):
        op.execute(f"""create trigger isolate_stream_{table} before insert or update on stream_{table}
                       for each row execute function isolated_write()""")
        if table not in ("control", "intent"):
            op.execute(f"""create trigger immutable_stream_{table} before update or delete on stream_{table}
                         for each row execute function stream_immutable()""")
