"""create prices table

Revision ID: 0001_create_prices_table
Revises: 
Create Date: 2026-03-13

"""
from __future__ import annotations

from alembic import op
import sqlalchemy as sa


revision = "0001_create_prices_table"
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "prices",
        sa.Column("id", sa.Integer(), primary_key=True, nullable=False),
        sa.Column("ticker", sa.String(length=16), nullable=False),
        sa.Column("price", sa.Numeric(24, 10), nullable=False),
        sa.Column("ts", sa.BigInteger(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
    )
    op.create_index("ix_prices_ticker", "prices", ["ticker"], unique=False)
    op.create_index("ix_prices_ts", "prices", ["ts"], unique=False)
    op.create_index("ix_prices_ticker_ts", "prices", ["ticker", "ts"], unique=False)


def downgrade() -> None:
    op.drop_index("ix_prices_ticker_ts", table_name="prices")
    op.drop_index("ix_prices_ts", table_name="prices")
    op.drop_index("ix_prices_ticker", table_name="prices")
    op.drop_table("prices")

