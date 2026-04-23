"""Add FK constraint on price_history.site_id → sites.id.

Revision ID: 20260320_0002
Revises: 20260320_0001
"""

from alembic import op

revision = "20260320_0002"
down_revision = "20260320_0001"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_foreign_key(
        "fk_price_history_site_id",
        "price_history",
        "sites",
        ["site_id"],
        ["id"],
        ondelete="CASCADE",
    )


def downgrade() -> None:
    op.drop_constraint("fk_price_history_site_id", "price_history", type_="foreignkey")
