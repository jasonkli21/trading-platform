"""Fictional explanation pins. Roll back by matched restore."""

from alembic import op

revision = "012"
down_revision = "011"


def upgrade():
    op.execute("""
    create table recommendation(
      id bigint generated always as identity primary key,
      proposal uuid not null references proposal(id),
      prior bigint references recommendation(id),
      analyzed timestamptz not null default clock_timestamp(),
      inputs jsonb not null, checksum text not null unique
    );
    create index recommendation_chain on recommendation(proposal,id);
    create unique index recommendation_successor on recommendation(prior);
    create unique index recommendation_publication on recommendation(
      proposal, (inputs->'composition'->>'revision'), (inputs->>'engine'),
      coalesce(inputs->>'note',''), coalesce(inputs->'run'->>'id','')
    );
    """)


def downgrade():
    raise RuntimeError("Restore the matched 011 archive")
