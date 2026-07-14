"""add message source tables

Revision ID: 7a3cf910ab3d
Revises: 
Create Date: 2026-07-14 02:20:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '7a3cf910ab3d'
down_revision: Union[str, None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # --- message_sources ---
    op.create_table(
        'message_sources',
        sa.Column('id', sa.Integer(), autoincrement=True, nullable=False),
        sa.Column('user_id', sa.Integer(), nullable=False),
        sa.Column('telegram_account_id', sa.Integer(), nullable=False),
        sa.Column('source_type', sa.String(length=50), nullable=False, server_default='saved_messages'),
        sa.Column('source_peer_id', sa.String(length=100), nullable=False),
        sa.Column('source_message_id', sa.Integer(), nullable=False),
        sa.Column('grouped_media_id', sa.String(length=100), nullable=True),
        sa.Column('source_mode', sa.String(length=20), nullable=False, server_default='copy'),
        sa.Column('content_type', sa.String(length=50), nullable=False),
        sa.Column('source_date', sa.DateTime(), nullable=False),
        sa.Column('cached_text_preview', sa.Text(), nullable=True),
        sa.Column('cached_file_name', sa.String(length=255), nullable=True),
        sa.Column('cached_file_size', sa.Integer(), nullable=True),
        sa.Column('cached_metadata', sa.JSON(), nullable=True),
        sa.Column('is_available', sa.Boolean(), nullable=False, server_default='true'),
        sa.Column('last_verified_at', sa.DateTime(), nullable=False),
        sa.Column('created_at', sa.DateTime(), nullable=False),
        sa.Column('updated_at', sa.DateTime(), nullable=False),
        sa.ForeignKeyConstraint(['telegram_account_id'], ['telegram_accounts.id'], ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['user_id'], ['users.id'], ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('id')
    )

    # --- message_source_collections ---
    op.create_table(
        'message_source_collections',
        sa.Column('id', sa.Integer(), autoincrement=True, nullable=False),
        sa.Column('user_id', sa.Integer(), nullable=False),
        sa.Column('telegram_account_id', sa.Integer(), nullable=False),
        sa.Column('name', sa.String(length=150), nullable=False),
        sa.Column('description', sa.Text(), nullable=True),
        sa.Column('source_mode', sa.String(length=20), nullable=False, server_default='copy'),
        sa.Column('sequence_mode', sa.String(length=50), nullable=False, server_default='all_order'),
        sa.Column('delay_between_messages', sa.Integer(), nullable=False, server_default='10'),
        sa.Column('is_active', sa.Boolean(), nullable=False, server_default='true'),
        sa.Column('created_at', sa.DateTime(), nullable=False),
        sa.Column('updated_at', sa.DateTime(), nullable=False),
        sa.Column('last_used_at', sa.DateTime(), nullable=True),
        sa.ForeignKeyConstraint(['telegram_account_id'], ['telegram_accounts.id'], ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['user_id'], ['users.id'], ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('id')
    )

    # --- message_source_collection_items ---
    op.create_table(
        'message_source_collection_items',
        sa.Column('id', sa.Integer(), autoincrement=True, nullable=False),
        sa.Column('collection_id', sa.Integer(), nullable=False),
        sa.Column('message_source_id', sa.Integer(), nullable=False),
        sa.Column('position', sa.Integer(), nullable=False, server_default='0'),
        sa.Column('grouped_media_id', sa.String(length=100), nullable=True),
        sa.Column('is_required', sa.Boolean(), nullable=False, server_default='true'),
        sa.Column('created_at', sa.DateTime(), nullable=False),
        sa.ForeignKeyConstraint(['collection_id'], ['message_source_collections.id'], ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['message_source_id'], ['message_sources.id'], ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('id')
    )

    # --- saved_message_caches ---
    op.create_table(
        'saved_message_caches',
        sa.Column('id', sa.Integer(), autoincrement=True, nullable=False),
        sa.Column('user_id', sa.Integer(), nullable=False),
        sa.Column('telegram_account_id', sa.Integer(), nullable=False),
        sa.Column('telegram_message_id', sa.Integer(), nullable=False),
        sa.Column('grouped_media_id', sa.String(length=100), nullable=True),
        sa.Column('message_date', sa.DateTime(), nullable=False),
        sa.Column('edit_date', sa.DateTime(), nullable=True),
        sa.Column('content_type', sa.String(length=50), nullable=False),
        sa.Column('text_preview', sa.Text(), nullable=True),
        sa.Column('file_name', sa.String(length=255), nullable=True),
        sa.Column('file_size', sa.Integer(), nullable=True),
        sa.Column('has_media', sa.Boolean(), nullable=False, server_default='false'),
        sa.Column('has_links', sa.Boolean(), nullable=False, server_default='false'),
        sa.Column('is_forwarded', sa.Boolean(), nullable=False, server_default='false'),
        sa.Column('is_available', sa.Boolean(), nullable=False, server_default='true'),
        sa.Column('metadata', sa.JSON(), nullable=True),
        sa.Column('synced_at', sa.DateTime(), nullable=False),
        sa.ForeignKeyConstraint(['telegram_account_id'], ['telegram_accounts.id'], ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['user_id'], ['users.id'], ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('id')
    )

    op.create_index('idx_saved_messages_account_msg', 'saved_message_caches', ['telegram_account_id', 'telegram_message_id'], unique=True)
    op.create_index('idx_saved_messages_date', 'saved_message_caches', ['message_date'], unique=False)
    op.create_index('idx_saved_messages_text', 'saved_message_caches', ['text_preview'], unique=False)


def downgrade() -> None:
    op.drop_index('idx_saved_messages_text', table_name='saved_message_caches')
    op.drop_index('idx_saved_messages_date', table_name='saved_message_caches')
    op.drop_index('idx_saved_messages_account_msg', table_name='saved_message_caches')
    op.drop_table('saved_message_caches')
    op.drop_table('message_source_collection_items')
    op.drop_table('message_source_collections')
    op.drop_table('message_sources')
