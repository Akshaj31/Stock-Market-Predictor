"""create tracked stocks

Revision ID: 0002_create_tracked_stocks
Revises: 0001_create_market_data_tables
Create Date: 2026-07-02
"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

revision: str = "0002_create_tracked_stocks"
down_revision: Union[str, Sequence[str], None] = "0001_create_market_data_tables"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "tracked_stocks",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("company_id", sa.Integer(), nullable=True),
        sa.Column("ticker", sa.String(length=32), nullable=False),
        sa.Column("active", sa.Boolean(), nullable=False),
        sa.Column("notes", sa.String(length=500), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.ForeignKeyConstraint(["company_id"], ["companies.id"], ondelete="SET NULL"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(op.f("ix_tracked_stocks_company_id"), "tracked_stocks", ["company_id"], unique=True)
    op.create_index(op.f("ix_tracked_stocks_ticker"), "tracked_stocks", ["ticker"], unique=True)


def downgrade() -> None:
    op.drop_index(op.f("ix_tracked_stocks_ticker"), table_name="tracked_stocks")
    op.drop_index(op.f("ix_tracked_stocks_company_id"), table_name="tracked_stocks")
    op.drop_table("tracked_stocks")
