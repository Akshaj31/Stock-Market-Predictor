"""add company fundamentals table

Revision ID: 0003_add_fundamentals
Revises: 0002_create_tracked_stocks
Create Date: 2026-07-03
"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "0003_add_fundamentals"
down_revision: Union[str, Sequence[str], None] = "0002_create_tracked_stocks"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "company_fundamentals",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("company_id", sa.Integer(), nullable=False),
        sa.Column("as_of_date", sa.Date(), nullable=False),
        sa.Column("pe_ratio", sa.Numeric(precision=18, scale=6), nullable=True),
        sa.Column("pb_ratio", sa.Numeric(precision=18, scale=6), nullable=True),
        sa.Column("dividend_yield", sa.Numeric(precision=18, scale=6), nullable=True),
        sa.Column("roe", sa.Numeric(precision=18, scale=6), nullable=True),
        sa.Column("roa", sa.Numeric(precision=18, scale=6), nullable=True),
        sa.Column("debt_to_equity", sa.Numeric(precision=18, scale=6), nullable=True),
        sa.Column("current_ratio", sa.Numeric(precision=18, scale=6), nullable=True),
        sa.Column("quick_ratio", sa.Numeric(precision=18, scale=6), nullable=True),
        sa.Column("profit_margin", sa.Numeric(precision=18, scale=6), nullable=True),
        sa.Column("gross_margin", sa.Numeric(precision=18, scale=6), nullable=True),
        sa.Column("revenue_per_share", sa.Numeric(precision=18, scale=6), nullable=True),
        sa.Column("book_value_per_share", sa.Numeric(precision=18, scale=6), nullable=True),
        sa.Column("earnings_per_share", sa.Numeric(precision=18, scale=6), nullable=True),
        sa.Column("forward_eps", sa.Numeric(precision=18, scale=6), nullable=True),
        sa.Column("peg_ratio", sa.Numeric(precision=18, scale=6), nullable=True),
        sa.Column("beta", sa.Numeric(precision=18, scale=6), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.ForeignKeyConstraint(["company_id"], ["companies.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(
        op.f("ix_company_fundamentals_company_date"),
        "company_fundamentals",
        ["company_id", "as_of_date"],
    )
    op.create_unique_constraint(
        "uq_fundamentals_company_date",
        "company_fundamentals",
        ["company_id", "as_of_date"],
    )


def downgrade() -> None:
    op.drop_constraint("uq_fundamentals_company_date", "company_fundamentals", type_="unique")
    op.drop_index(op.f("ix_company_fundamentals_company_date"), table_name="company_fundamentals")
    op.drop_table("company_fundamentals")
