"""Immutable local research inputs, decisions and paper results."""

from alembic import op

revision = "004"
down_revision = "003"


def upgrade():
    op.execute("""
    alter table workspace add column paper_time timestamptz;
    create table paper_visibility (
      stamp bigint generated always as identity primary key, written timestamptz not null,
      confirmed timestamptz check (confirmed>=written)
    );
    create index pending_paper on paper_visibility(stamp) where confirmed is null;
    create function mark_paper() returns trigger language plpgsql as $$
    begin
      insert into paper_visibility(written) values(
        greatest(new.at,coalesce((select paper_time from workspace),clock_timestamp()))
      ) returning stamp into new.stamp;
      return new;
    end $$;

    create table dataset(
      id uuid primary key default gen_random_uuid(), stream text not null, rev int not null,
      at timestamptz not null, stamp bigint not null references paper_visibility,
      digest text unique not null, generation text not null, info jsonb not null,
      unique(stream,rev)
    );
    create table draft(
      id uuid primary key default gen_random_uuid(), portfolio text not null,
      at timestamptz not null, prior int not null, fictional boolean not null,
      body jsonb not null, digest text not null
    );
    create table holding(
      id uuid primary key references draft, portfolio text not null, rev int not null,
      source_rev text not null, at timestamptz not null, stamp bigint not null references paper_visibility,
      unique(portfolio,rev), unique(portfolio,source_rev)
    );
    create table trial(
      id uuid primary key default gen_random_uuid(), parent uuid references trial,
      dataset uuid not null references dataset, portfolio text, at timestamptz not null,
      spec jsonb not null, digest text not null
    );
    create index trials_by_input on trial(dataset);
    create table stage(
      trial uuid references trial, rev int, name text not null, at timestamptz not null,
      stamp bigint not null references paper_visibility, reason text not null, evidence text not null,
      actor text not null default 'owner', primary key(trial,rev)
    );
    create table proposal(
      id uuid primary key default gen_random_uuid(), trial uuid not null references trial,
      session date not null, rev int not null, stage_rev int not null,
      dataset uuid not null references dataset, snapshot uuid not null references holding,
      at timestamptz not null, expires timestamptz not null,
      body jsonb not null, digest text not null, unique(trial,session,rev),
      foreign key(trial,stage_rev) references stage
    );
    create index cards_by_input on proposal(dataset);
    create index cards_by_snapshot on proposal(snapshot);
    create table decision(
      proposal uuid references proposal, seq int, at timestamptz not null,
      stamp bigint not null references paper_visibility, choice text not null, body jsonb not null,
      digest text not null, primary key(proposal,seq)
    );
    create unique index terminal_choice on decision(proposal) where choice<>'defer';
    create table paper_run(
      id uuid primary key default gen_random_uuid(), trial uuid not null references trial,
      dataset uuid not null references dataset, forward boolean not null,
      at timestamptz not null, manifest jsonb not null, digest text not null,
      job text unique not null references work, unique(trial,digest)
    );
    create index runs_by_input on paper_run(dataset);
    create table paper_result(
      run uuid primary key references paper_run, at timestamptz not null,
      summary jsonb not null, digest text not null, generation text not null
    );
    """)
    for table in ("holding", "dataset", "stage", "decision"):
        op.execute(f"""create trigger mark_{table} before insert on {table}
                     for each row execute function mark_paper()""")
