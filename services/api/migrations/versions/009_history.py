"""Private synthetic history. Restore matching 008 backups for rollback."""

from alembic import op

revision = "009"
down_revision = "008"


def upgrade():
    op.execute("""
    create table history_chunk(
      name text primary key, plan jsonb not null, attempts int not null default 0,
      token uuid, lease timestamptz, attempted timestamptz, error text,
      received timestamptz, validated timestamptz, visible timestamptz,
      source text unique, bytes integer check(bytes between 1 and 4194304),
      check(visible is null or (source is not null and validated is not null and received is not null
        and received<=validated and validated<=visible)));
    create table history_fact(
      chunk text not null references history_chunk, entity text not null,
      series text not null, day date not null, published timestamptz not null,
      body jsonb not null, ref text unique not null,
      primary key(entity,series,day,published));
    create index history_inputs on history_fact(chunk);
    create table history_snapshot(
      id text primary key, economic text not null, request jsonb not null,
      sources jsonb not null, created timestamptz not null default clock_timestamp(),
      parent text references history_snapshot);
    create table history_bridge(
      snapshot text primary key references history_snapshot,
      dataset uuid not null references dataset, trial uuid references trial);
    """)
