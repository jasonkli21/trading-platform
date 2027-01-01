"""Isolated strategy studies. Rollback by matching private restore."""

from alembic import op

revision = "010"
down_revision = "009"


def upgrade():
    op.execute("""
    create table strategy_scope(singleton boolean primary key check(singleton), owner uuid not null default gen_random_uuid());
    insert into strategy_scope(singleton) values(true);
    create table study(
      id text primary key, snapshot text not null references history_snapshot,
      parent text references study, protocol jsonb not null,
      created timestamptz not null default clock_timestamp(), rev int not null default 1,
      lifecycle text not null default 'active' check(lifecycle in ('active','rejected','suspended','retired')),
      reason text, state text not null default 'registered' check(state in ('registered','running','completed','failed','cancelled')),
      attempt int not null default 0 check(attempt between 0 and 3), lease timestamptz,
      selection jsonb, exposed timestamptz, result text, summary jsonb,
      check((state='completed')=(result is not null)),check((state='running')=(lease is not null)));
    create table study_attempt(
      study text references study, attempt int not null, started timestamptz default clock_timestamp(),
      outcome text, trials jsonb not null default '{}'::jsonb, primary key(study,attempt));
    """)
