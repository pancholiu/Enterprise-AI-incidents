"""baseline

Revision ID: 5e8ad44850c8
Revises:
Create Date: 2026-12-05 22:33:53.554695
"""

from collections.abc import Sequence

# revision identifiers, used by Alembic.
revision: str = "5e8ad44850c8"
down_revision: str | Sequence[str] | None = None
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    """Upgrade schema."""
    pass


def downgrade() -> None:
    """Downgrade schema."""
    pass
