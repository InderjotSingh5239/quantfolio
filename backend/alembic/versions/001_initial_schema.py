"""Initial database schema with TimescaleDB hypertable support

Revision ID: 001_initial_schema
Revises: 
Create Date: 2026-09-06 00:00:00.000000

"""
from typing import Sequence, Union
from alembic import op
import sqlalchemy as sa


revision: str = '001_initial_schema'
down_revision: Union[str, None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # 1. Users table
    op.create_table(
        'users',
        sa.Column('id', sa.String(length=36), nullable=False),
        sa.Column('email', sa.String(length=255), nullable=False),
        sa.Column('auth_provider_id', sa.String(length=255), nullable=False),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), nullable=False),
        sa.PrimaryKeyConstraint('id'),
    )
    op.create_index('ix_users_email', 'users', ['email'], unique=True)
    op.create_index('ix_users_auth_provider_id', 'users', ['auth_provider_id'], unique=True)

    # 2. Portfolios table
    op.create_table(
        'portfolios',
        sa.Column('id', sa.String(length=36), nullable=False),
        sa.Column('user_id', sa.String(length=36), nullable=False),
        sa.Column('name', sa.String(length=255), nullable=False),
        sa.Column('base_currency', sa.String(length=10), nullable=False, server_default='USD'),
        sa.Column('description', sa.Text(), nullable=True),
        sa.Column('cash', sa.Numeric(precision=18, scale=4), nullable=False, server_default='0.0000'),
        sa.Column('is_active', sa.Boolean(), nullable=False, server_default='true'),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(['user_id'], ['users.id'], ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('id'),
    )
    op.create_index('ix_portfolios_user_id', 'portfolios', ['user_id'])

    # 3. Assets table
    op.create_table(
        'assets',
        sa.Column('id', sa.String(length=36), nullable=False),
        sa.Column('symbol', sa.String(length=20), nullable=False),
        sa.Column('name', sa.String(length=255), nullable=False),
        sa.Column('asset_type', sa.Enum('STOCK', 'ETF', 'CRYPTO', name='assettype'), nullable=False),
        sa.Column('exchange', sa.String(length=50), nullable=False, server_default='NASDAQ'),
        sa.Column('currency', sa.String(length=10), nullable=False, server_default='USD'),
        sa.Column('provider_symbol', sa.String(length=50), nullable=True),
        sa.Column('metadata_json', sa.JSON(), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), nullable=False),
        sa.PrimaryKeyConstraint('id'),
        sa.UniqueConstraint('symbol', 'exchange', 'asset_type', name='uq_asset_symbol_exchange_type'),
    )
    op.create_index('ix_assets_symbol', 'assets', ['symbol'])

    # 4. Holdings table
    op.create_table(
        'holdings',
        sa.Column('id', sa.String(length=36), nullable=False),
        sa.Column('portfolio_id', sa.String(length=36), nullable=False),
        sa.Column('asset_id', sa.String(length=36), nullable=False),
        sa.Column('quantity', sa.Numeric(precision=18, scale=8), nullable=False, server_default='0.0'),
        sa.Column('average_cost', sa.Numeric(precision=18, scale=4), nullable=False, server_default='0.0'),
        sa.Column('current_price', sa.Numeric(precision=18, scale=4), nullable=False, server_default='0.0'),
        sa.Column('current_value', sa.Numeric(precision=18, scale=4), nullable=False, server_default='0.0'),
        sa.Column('unrealized_pnl', sa.Numeric(precision=18, scale=4), nullable=False, server_default='0.0'),
        sa.Column('unrealized_pnl_percent', sa.Numeric(precision=10, scale=4), nullable=False, server_default='0.0'),
        sa.Column('updated_at', sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(['portfolio_id'], ['portfolios.id'], ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['asset_id'], ['assets.id'], ondelete='RESTRICT'),
        sa.PrimaryKeyConstraint('id'),
        sa.UniqueConstraint('portfolio_id', 'asset_id', name='uq_portfolio_asset_holding'),
    )
    op.create_index('ix_holdings_portfolio_id', 'holdings', ['portfolio_id'])
    op.create_index('ix_holdings_asset_id', 'holdings', ['asset_id'])

    # 5. Transactions table
    op.create_table(
        'transactions',
        sa.Column('id', sa.String(length=36), nullable=False),
        sa.Column('portfolio_id', sa.String(length=36), nullable=False),
        sa.Column('asset_id', sa.String(length=36), nullable=True),
        sa.Column('type', sa.Enum('BUY', 'SELL', 'DEPOSIT', 'WITHDRAWAL', 'DIVIDEND', name='transactiontype'), nullable=False),
        sa.Column('quantity', sa.Numeric(precision=18, scale=8), nullable=False, server_default='0.0'),
        sa.Column('price', sa.Numeric(precision=18, scale=4), nullable=False, server_default='0.0'),
        sa.Column('fees', sa.Numeric(precision=18, scale=4), nullable=False, server_default='0.0'),
        sa.Column('currency', sa.String(length=10), nullable=False, server_default='USD'),
        sa.Column('timestamp', sa.DateTime(timezone=True), nullable=False),
        sa.Column('external_id', sa.String(length=255), nullable=True),
        sa.Column('notes', sa.Text(), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(['portfolio_id'], ['portfolios.id'], ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['asset_id'], ['assets.id'], ondelete='RESTRICT'),
        sa.PrimaryKeyConstraint('id'),
        sa.UniqueConstraint('external_id'),
    )
    op.create_index('ix_transactions_portfolio_timestamp', 'transactions', ['portfolio_id', 'timestamp'])
    op.create_index('ix_transactions_asset_timestamp', 'transactions', ['asset_id', 'timestamp'])

    # 6. Price Bars table (TimescaleDB hypertable compatible)
    op.create_table(
        'price_bars',
        sa.Column('asset_id', sa.String(length=36), nullable=False),
        sa.Column('timestamp', sa.DateTime(timezone=True), nullable=False),
        sa.Column('interval', sa.String(length=10), nullable=False, server_default='1d'),
        sa.Column('open', sa.Numeric(precision=18, scale=4), nullable=False),
        sa.Column('high', sa.Numeric(precision=18, scale=4), nullable=False),
        sa.Column('low', sa.Numeric(precision=18, scale=4), nullable=False),
        sa.Column('close', sa.Numeric(precision=18, scale=4), nullable=False),
        sa.Column('volume', sa.Numeric(precision=24, scale=4), nullable=False, server_default='0.0'),
        sa.Column('provider', sa.String(length=50), nullable=False, server_default='alpaca'),
        sa.ForeignKeyConstraint(['asset_id'], ['assets.id'], ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('asset_id', 'timestamp', 'interval', name='pk_price_bars'),
    )
    op.create_index('ix_price_bars_asset_timestamp', 'price_bars', ['asset_id', 'timestamp'])

    # 7. Portfolio Snapshots table
    op.create_table(
        'portfolio_snapshots',
        sa.Column('id', sa.String(length=36), nullable=False),
        sa.Column('portfolio_id', sa.String(length=36), nullable=False),
        sa.Column('timestamp', sa.DateTime(timezone=True), nullable=False),
        sa.Column('total_value', sa.Numeric(precision=18, scale=4), nullable=False),
        sa.Column('cash', sa.Numeric(precision=18, scale=4), nullable=False),
        sa.Column('daily_return', sa.Float(), nullable=False, server_default='0.0'),
        sa.Column('cumulative_return', sa.Float(), nullable=False, server_default='0.0'),
        sa.Column('metrics', sa.JSON(), nullable=True),
        sa.ForeignKeyConstraint(['portfolio_id'], ['portfolios.id'], ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('id'),
    )
    op.create_index('ix_portfolio_snapshots_portfolio_timestamp', 'portfolio_snapshots', ['portfolio_id', 'timestamp'])

    # 8. Jobs table
    op.create_table(
        'jobs',
        sa.Column('id', sa.String(length=36), nullable=False),
        sa.Column('user_id', sa.String(length=36), nullable=False),
        sa.Column('type', sa.String(length=50), nullable=False),
        sa.Column('status', sa.Enum('QUEUED', 'RUNNING', 'COMPLETED', 'FAILED', 'CANCELLED', name='jobstatus'), nullable=False),
        sa.Column('progress', sa.Integer(), nullable=False, server_default='0'),
        sa.Column('parameters', sa.JSON(), nullable=True),
        sa.Column('result', sa.JSON(), nullable=True),
        sa.Column('error_message', sa.Text(), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False),
        sa.Column('started_at', sa.DateTime(timezone=True), nullable=True),
        sa.Column('completed_at', sa.DateTime(timezone=True), nullable=True),
        sa.ForeignKeyConstraint(['user_id'], ['users.id'], ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('id'),
    )
    op.create_index('ix_jobs_user_status', 'jobs', ['user_id', 'status'])

    # 9. Alerts table
    op.create_table(
        'alerts',
        sa.Column('id', sa.String(length=36), nullable=False),
        sa.Column('user_id', sa.String(length=36), nullable=False),
        sa.Column('portfolio_id', sa.String(length=36), nullable=False),
        sa.Column('type', sa.Enum('MAX_DRAWDOWN', 'VOLATILITY_SPIKE', 'CONCENTRATION_LIMIT', 'PRICE_THRESHOLD', name='alerttype'), nullable=False),
        sa.Column('threshold', sa.Numeric(precision=18, scale=4), nullable=False),
        sa.Column('enabled', sa.Boolean(), nullable=False, server_default='true'),
        sa.Column('last_triggered_at', sa.DateTime(timezone=True), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(['user_id'], ['users.id'], ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['portfolio_id'], ['portfolios.id'], ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('id'),
    )
    op.create_index('ix_alerts_portfolio_enabled', 'alerts', ['portfolio_id', 'enabled'])


def downgrade() -> None:
    op.drop_table('alerts')
    op.drop_table('jobs')
    op.drop_table('portfolio_snapshots')
    op.drop_table('price_bars')
    op.drop_table('transactions')
    op.drop_table('holdings')
    op.drop_table('assets')
    op.drop_table('portfolios')
    op.drop_table('users')
