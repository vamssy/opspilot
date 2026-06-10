"""agent_turns: persist real per-node LangGraph trace

Revision ID: c1d2e3f4a5b6
Revises: b4ce85a51623
Create Date: 2026-06-09 19:10:00.000000
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

revision: str = 'c1d2e3f4a5b6'
down_revision: Union[str, None] = 'b4ce85a51623'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        'agent_turns',
        sa.Column('conversation_id', sa.UUID(), nullable=False),
        sa.Column('turn_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('trace_id', sa.Text(), nullable=False),
        sa.Column('intent', sa.String(length=20), nullable=True),
        sa.Column('confidence', sa.Numeric(precision=3, scale=2), nullable=True),
        sa.Column('escalated', sa.Boolean(), nullable=False),
        sa.Column('escalation_reason', sa.String(length=40), nullable=True),
        sa.Column('total_ms', sa.Integer(), nullable=True),
        sa.Column('steps', postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column('id', sa.UUID(), nullable=False),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.ForeignKeyConstraint(['conversation_id'], ['conversations.id']),
        sa.PrimaryKeyConstraint('id'),
    )
    op.create_index(
        'ix_agent_turns_conv_created', 'agent_turns', ['conversation_id', 'created_at']
    )


def downgrade() -> None:
    op.drop_index('ix_agent_turns_conv_created', table_name='agent_turns')
    op.drop_table('agent_turns')
