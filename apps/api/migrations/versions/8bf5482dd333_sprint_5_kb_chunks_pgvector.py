"""sprint 5 kb_chunks pgvector

Revision ID: 8bf5482dd333
Revises: 5fac9fc6a7a2
Create Date: 2026-06-02 10:52:00.463138
"""
from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op
from pgvector.sqlalchemy import Vector
from sqlalchemy.dialects import postgresql

revision: str = '8bf5482dd333'
down_revision: Union[str, None] = '5fac9fc6a7a2'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # pgvector extension must exist before the vector column is created.
    op.execute("CREATE EXTENSION IF NOT EXISTS vector")
    op.create_table(
        'kb_chunks',
        sa.Column('namespace', sa.String(length=20), nullable=False),
        sa.Column('source', sa.Text(), nullable=False),
        sa.Column('chunk_index', sa.Integer(), nullable=False),
        sa.Column('text', sa.Text(), nullable=False),
        sa.Column('embedding', Vector(384), nullable=False),
        sa.Column('metadata', postgresql.JSONB(astext_type=sa.Text()), nullable=True),
        sa.Column('id', sa.UUID(), nullable=False),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.PrimaryKeyConstraint('id'),
    )
    op.create_index(op.f('ix_kb_chunks_namespace'), 'kb_chunks', ['namespace'], unique=False)
    # HNSW index for fast cosine-distance search.
    op.execute(
        "CREATE INDEX ix_kb_chunks_embedding ON kb_chunks "
        "USING hnsw (embedding vector_cosine_ops)"
    )


def downgrade() -> None:
    op.drop_index('ix_kb_chunks_embedding', table_name='kb_chunks')
    op.drop_index(op.f('ix_kb_chunks_namespace'), table_name='kb_chunks')
    op.drop_table('kb_chunks')
