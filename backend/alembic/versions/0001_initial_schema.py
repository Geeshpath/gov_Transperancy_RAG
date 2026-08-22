"""initial schema

Revision ID: 0001_initial
Revises:
Create Date: 2026-08-22

"""
from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "0001_initial"
down_revision: Union[str, None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    document_status = postgresql.ENUM(
        "pending", "downloading", "extracting", "chunking", "embedding", "indexed", "failed",
        name="document_status",
    )
    document_source_type = postgresql.ENUM(
        "court_opinion", "docket_entry", "statute", "regulation", "agency_report", "other",
        name="document_source_type",
    )
    user_role = postgresql.ENUM("viewer", "researcher", "admin", name="user_role")
    ingestion_job_status = postgresql.ENUM(
        "queued", "running", "completed", "completed_with_errors", "failed", name="ingestion_job_status"
    )

    bind = op.get_bind()
    document_status.create(bind, checkfirst=True)
    document_source_type.create(bind, checkfirst=True)
    user_role.create(bind, checkfirst=True)
    ingestion_job_status.create(bind, checkfirst=True)

    op.create_table(
        "users",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("email", sa.String(320), nullable=False, unique=True),
        sa.Column("hashed_password", sa.String(256), nullable=False),
        sa.Column("full_name", sa.String(256)),
        sa.Column("role", user_role, nullable=False, server_default="viewer"),
        sa.Column("is_active", sa.Boolean, nullable=False, server_default=sa.true()),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
    )
    op.create_index("ix_users_email", "users", ["email"])

    op.create_table(
        "documents",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("source_url", sa.String(2048), nullable=False),
        sa.Column("source_type", document_source_type, nullable=False, server_default="court_opinion"),
        sa.Column("external_id", sa.String(256)),
        sa.Column("checksum_sha256", sa.String(64), nullable=False, unique=True),
        sa.Column("case_name", sa.String(1024)),
        sa.Column("court", sa.String(256)),
        sa.Column("docket_number", sa.String(128)),
        sa.Column("judge", sa.String(256)),
        sa.Column("filed_date", sa.DateTime(timezone=True)),
        sa.Column("citation", sa.String(512)),
        sa.Column("jurisdiction", sa.String(128)),
        sa.Column("title", sa.String(1024), nullable=False),
        sa.Column("raw_text", sa.Text),
        sa.Column("cleaned_text", sa.Text),
        sa.Column("extra_metadata", postgresql.JSONB, nullable=False, server_default="{}"),
        sa.Column("status", document_status, nullable=False, server_default="pending"),
        sa.Column("error_message", sa.Text),
        sa.Column("chunk_count", sa.Integer, nullable=False, server_default="0"),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
    )
    op.create_index("ix_documents_court_date", "documents", ["court", "filed_date"])
    op.create_index("ix_documents_status", "documents", ["status"])
    op.create_index("ix_documents_external_id", "documents", ["external_id"])

    op.create_table(
        "document_chunks",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("document_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("documents.id", ondelete="CASCADE"), nullable=False),
        sa.Column("chunk_index", sa.Integer, nullable=False),
        sa.Column("text", sa.Text, nullable=False),
        sa.Column("token_count", sa.Integer, nullable=False, server_default="0"),
        sa.Column("section_heading", sa.String(512)),
        sa.Column("start_char", sa.Integer),
        sa.Column("end_char", sa.Integer),
        sa.Column("pinecone_vector_id", sa.String(128), unique=True),
        sa.Column("embedding_model", sa.String(128)),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
    )
    op.create_index("ix_chunks_document_position", "document_chunks", ["document_id", "chunk_index"])
    op.create_index("ix_chunks_document_id", "document_chunks", ["document_id"])
    op.create_index("ix_chunks_pinecone_vector_id", "document_chunks", ["pinecone_vector_id"])

    op.create_table(
        "chat_sessions",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("user_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("users.id", ondelete="SET NULL")),
        sa.Column("title", sa.String(512)),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
    )

    op.create_table(
        "chat_turns",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("session_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("chat_sessions.id", ondelete="CASCADE"), nullable=False),
        sa.Column("question", sa.Text, nullable=False),
        sa.Column("answer", sa.Text),
        sa.Column("retrieved_chunk_ids", postgresql.JSONB, nullable=False, server_default="[]"),
        sa.Column("retrieval_scores", postgresql.JSONB, nullable=False, server_default="{}"),
        sa.Column("llm_provider", sa.String(64)),
        sa.Column("llm_model", sa.String(128)),
        sa.Column("prompt_tokens", sa.Integer),
        sa.Column("completion_tokens", sa.Integer),
        sa.Column("latency_retrieval_ms", sa.Float),
        sa.Column("latency_rerank_ms", sa.Float),
        sa.Column("latency_generation_ms", sa.Float),
        sa.Column("latency_total_ms", sa.Float),
        sa.Column("was_cache_hit", sa.Boolean, nullable=False, server_default=sa.false()),
        sa.Column("flagged_low_confidence", sa.Boolean, nullable=False, server_default=sa.false()),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
    )
    op.create_index("ix_chat_turns_session_id", "chat_turns", ["session_id"])

    op.create_table(
        "ingestion_jobs",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("source", sa.String(128), nullable=False),
        sa.Column("query_params", postgresql.JSONB, nullable=False, server_default="{}"),
        sa.Column("status", ingestion_job_status, nullable=False, server_default="queued"),
        sa.Column("documents_found", sa.Integer, nullable=False, server_default="0"),
        sa.Column("documents_ingested", sa.Integer, nullable=False, server_default="0"),
        sa.Column("documents_failed", sa.Integer, nullable=False, server_default="0"),
        sa.Column("log", sa.Text),
        sa.Column("error_message", sa.Text),
        sa.Column("started_at", sa.DateTime(timezone=True)),
        sa.Column("completed_at", sa.DateTime(timezone=True)),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
    )


def downgrade() -> None:
    op.drop_table("ingestion_jobs")
    op.drop_table("chat_turns")
    op.drop_table("chat_sessions")
    op.drop_table("document_chunks")
    op.drop_table("documents")
    op.drop_table("users")

    bind = op.get_bind()
    postgresql.ENUM(name="ingestion_job_status").drop(bind, checkfirst=True)
    postgresql.ENUM(name="user_role").drop(bind, checkfirst=True)
    postgresql.ENUM(name="document_source_type").drop(bind, checkfirst=True)
    postgresql.ENUM(name="document_status").drop(bind, checkfirst=True)
