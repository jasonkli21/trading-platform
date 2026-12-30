"""Single owner per database. Input and output history is append only."""

from alembic import op

revision = "001"
down_revision = None


def upgrade():
    op.execute("""
    create table workspace (
      singleton boolean primary key default true check(singleton),
      mode text not null check(mode in ('demo','test','connected')), simulated timestamptz,
      heartbeat timestamptz, duplicates bigint not null default 0
    );
    create table entity(
      id uuid primary key default gen_random_uuid(), source text unique not null
    );
    create table version (
      id uuid not null, kind text not null, rev int not null,
      at timestamptz not null, spec jsonb not null,
      primary key(id,rev)
    );
    create index dated_versions on version(kind,at);
    create table command (
      key text primary key, route text not null, digest text not null, result jsonb not null
    );
    create table evidence (
      id uuid primary key default gen_random_uuid(), seq bigint generated always as identity,
      source text not null references entity(source), kind text not null,
      period date not null, published timestamptz, seen timestamptz not null, recorded timestamptz not null,
      verified timestamptz, data jsonb not null, digest text not null, generation text not null,
      predecessor uuid references evidence,
      unique(source,kind,period,digest,predecessor) 
    );
    create unique index unique_root on evidence(source,kind,period,digest) where predecessor is null;
    create index available on evidence(source,period,recorded);
    create index successors on evidence(predecessor);
    create table thesis (
      id uuid primary key default gen_random_uuid(), seq bigint generated always as identity,
      question uuid not null, rev integer not null, at timestamptz not null,
      body jsonb not null, foreign key(question,rev) references version
    );
    create index timeline on thesis(question,at,seq);
    create table dependency (
      claim uuid references thesis, input uuid references evidence, primary key(claim,input)
    );
    create index affected on dependency(input);
    create table poll (
      seq bigint generated always as identity primary key, source text not null,
      at timestamptz not null, status text not null, ok boolean not null, due timestamptz not null,
      checkpoint text
    );
    create index checks on poll(source,at,seq);
    create table incident (
      id uuid primary key default gen_random_uuid(), source text not null, opened timestamptz not null,
      reason text not null, closed timestamptz
    );
    create unique index one_incident on incident(source) where closed is null;
    create table work (
      key text primary key, kind text not null, payload jsonb not null, priority int not null,
      created timestamptz not null, due timestamptz not null, attempts integer not null default 0,
      token uuid, until_at timestamptz, state text not null default 'ready', reason text
    );
    create index due_work on work(priority,due) where state in ('ready','leased');
    create table throttle (name text primary key, slot timestamptz not null);
    create table scheduled (
      session date primary key, cutoff timestamptz unique not null, zone text not null,
      calendar text not null, schedule_rev int not null
    );
    create table report (
      id uuid primary key default gen_random_uuid(), cutoff timestamptz unique not null references scheduled(cutoff),
      created timestamptz not null, manifest jsonb not null, artifact jsonb not null, digest text not null
    );
    create table report_input (
      report_id uuid references report, input uuid references evidence, primary key(report_id,input)
    );
    create index stale_reports on report_input(input);
    create table correction (
      id uuid primary key default gen_random_uuid(), report_id uuid references report,
      at timestamptz not null, input uuid references evidence, claim uuid references thesis,
      unique(report_id,input)
    );
    create table inbox (
      key text primary key, at timestamptz not null, message text not null, ref uuid
    );
    create table delivery (
      key text primary key, created timestamptz not null, status text not null, destination text not null
    );
    create table attempt (
      key text references delivery, num int not null, at timestamptz not null, status text not null,
      capture jsonb, primary key(key,num)
    );
    """)
