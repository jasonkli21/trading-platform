"""Bind a notification opt-in to the authenticated owner in that preference version."""

from alembic import op

revision = "002"
down_revision = "001"


def upgrade():
    op.execute("""
      alter table version add column recipient text;
      create index one_poll_lookup on work ((payload->>'source'),kind,created);
      create index dated_checks on poll(source,at desc,seq desc) where ok;
      create index dated_reports on report(cutoff desc);
    """)
