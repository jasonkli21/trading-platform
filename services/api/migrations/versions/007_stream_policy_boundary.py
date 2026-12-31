"""Persist the research visibility boundary separately from the consumed cursor."""

from alembic import op

revision = "007"
down_revision = "006"


def upgrade():
    # Existing policy digests predate this field. Never rewrite those records.
    op.execute("alter table stream_policy add column thesis_boundary bigint")
