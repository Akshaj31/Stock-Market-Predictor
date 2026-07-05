"""create stock_features table

Revision ID: 0004_create_stock_features
Revises: 0003_add_fundamentals
Create Date: 2026-07-04
"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "0004_create_stock_features"
down_revision: Union[str, Sequence[str], None] = "0003_add_fundamentals"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "stock_features",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("company_id", sa.Integer(), nullable=False),
        sa.Column("date", sa.Date(), nullable=False),
        sa.Column("source", sa.String(length=64), nullable=False, server_default="yahoo"),
        sa.Column("daily_return", sa.Numeric(precision=18, scale=6), nullable=True),
        sa.Column("weekly_return", sa.Numeric(precision=18, scale=6), nullable=True),
        sa.Column("monthly_return", sa.Numeric(precision=18, scale=6), nullable=True),
        sa.Column("sma20", sa.Numeric(precision=18, scale=6), nullable=True),
        sa.Column("sma50", sa.Numeric(precision=18, scale=6), nullable=True),
        sa.Column("sma100", sa.Numeric(precision=18, scale=6), nullable=True),
        sa.Column("sma200", sa.Numeric(precision=18, scale=6), nullable=True),
        sa.Column("ema20", sa.Numeric(precision=18, scale=6), nullable=True),
        sa.Column("ema50", sa.Numeric(precision=18, scale=6), nullable=True),
        sa.Column("rsi14", sa.Numeric(precision=18, scale=6), nullable=True),
        sa.Column("macd", sa.Numeric(precision=18, scale=6), nullable=True),
        sa.Column("macd_signal", sa.Numeric(precision=18, scale=6), nullable=True),
        sa.Column("macd_histogram", sa.Numeric(precision=18, scale=6), nullable=True),
        sa.Column("bollinger_upper", sa.Numeric(precision=18, scale=6), nullable=True),
        sa.Column("bollinger_lower", sa.Numeric(precision=18, scale=6), nullable=True),
        sa.Column("atr14", sa.Numeric(precision=18, scale=6), nullable=True),
        sa.Column("volatility20", sa.Numeric(precision=18, scale=6), nullable=True),
        sa.Column("price_vs_52w_high", sa.Numeric(precision=18, scale=6), nullable=True),
        sa.Column("volume_ma20", sa.Numeric(precision=18, scale=6), nullable=True),
        sa.Column("volume_change", sa.Numeric(precision=18, scale=6), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.ForeignKeyConstraint(["company_id"], ["companies.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(
        op.f("ix_stock_features_company_date"),
        "stock_features",
        ["company_id", "date"],
    )
    op.create_unique_constraint(
        "uq_stock_features_company_date_source",
        "stock_features",
        ["company_id", "date", "source"],
    )


def downgrade() -> None:
    op.drop_constraint("uq_stock_features_company_date_source", "stock_features", type_="unique")
    op.drop_index(op.f("ix_stock_features_company_date"), table_name="stock_features")
    op.drop_table("stock_features")
