"""add incident is_protected

Revision ID: c7f3e91b2d45
Revises: a4dcbbb00d28
Create Date: 2026-12-12 18:00:00.000000
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

# revision identifiers, used by Alembic.
revision: str = "c7f3e91b2d45"
down_revision: str | Sequence[str] | None = "a4dcbbb00d28"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    """Upgrade schema."""
    # The server default fills existing rows, so the column can be NOT NULL in one step.
    # Every existing row becomes deletable: which rows are sample data is not knowable here.
    # Re-run the seed script (`--reset`) to get protected sample incidents.
    op.add_column(
        "incidents",
        sa.Column("is_protected", sa.Boolean(), server_default=sa.false(), nullable=False),
    )


def downgrade() -> None:
    """Downgrade schema."""
    op.drop_column("incidents", "is_protected")
