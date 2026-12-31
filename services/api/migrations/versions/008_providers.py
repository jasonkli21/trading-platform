"""Synthetic reservations and normalized local evidence, isolated from M1 throttles."""

from alembic import op

revision = "008"
down_revision = "007"


def upgrade():
    op.execute("""
    create table provider_attempt(
      id bigserial primary key, account text not null, operation text not null,
      logical text not null, request text not null, policy text not null,
      origin text not null check(origin='loopback'), cost bigint not null,
      at timestamptz not null, outcome text not null default 'uncertain',
      retry timestamptz);
    create index provider_limits on provider_attempt(account,at);
    create table provider_lease(
      key text primary key, token text not null, expires timestamptz not null);
    create table provider_result(
      id bigserial primary key, key text not null, logical text unique not null,
      operation text not null, origin text not null check(origin='loopback'),
      schema_version int not null, policy text not null, body jsonb not null,
      digest text not null, previous bigint references provider_result,
      received timestamptz not null, visible timestamptz, expires timestamptz not null);
    create index provider_cache on provider_result(key,id desc);
    create table provider_file(
      preview text primary key, dataset uuid not null references dataset(id),
      format text not null, bytes_digest text not null, manifest text not null,
      received timestamptz not null default clock_timestamp());
    create table provider_demo(id int primary key check(id=1), proof text not null);
    """)
