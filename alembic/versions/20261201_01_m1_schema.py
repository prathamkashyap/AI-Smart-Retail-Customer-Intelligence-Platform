"""Establish the M1 relational schema and adopt compatible M0 tables.

Revision ID: 20261201_01
Revises:
Create Date: 2026-12-01
"""

from alembic import op
import sqlalchemy as sa

revision = "20261201_01"
down_revision = None
branch_labels = None
depends_on = None

LEGACY_COLUMNS = {
    "customers": {"id", "customer_code", "name", "created_at"},
    "customer_visits": {"id", "customer_id", "customer_code", "visit_time", "confidence", "status"},
    "reviews": {"id", "text", "sentiment", "confidence", "created_at"},
    "chat_logs": {"id", "user_message", "bot_response", "intent", "confidence", "created_at"},
    "predictions": {"id", "prediction_type", "category", "confidence", "created_at"},
}


def _table_names() -> set[str]:
    return set(sa.inspect(op.get_bind()).get_table_names())


def _assert_compatible_legacy(tables: set[str]) -> None:
    for table, required in LEGACY_COLUMNS.items():
        if table not in tables:
            raise RuntimeError(f"Legacy schema is incomplete: missing table {table!r}.")
        actual = {column["name"] for column in sa.inspect(op.get_bind()).get_columns(table)}
        missing = required - actual
        if missing:
            raise RuntimeError(f"Legacy schema is incompatible: {table!r} is missing {sorted(missing)!r}.")


def _create_latest_schema() -> None:
    op.create_table(
        "customers",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("customer_code", sa.String(50), nullable=False, unique=True),
        sa.Column("name", sa.String(100), nullable=False),
        sa.Column("source", sa.String(30), nullable=False, server_default="operator"),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.CheckConstraint("length(customer_code) BETWEEN 3 AND 50", name="ck_customers_customer_code_length"),
    )
    op.create_index("ix_customers_customer_code", "customers", ["customer_code"])
    op.create_table(
        "customer_visits",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("customer_id", sa.Integer(), sa.ForeignKey("customers.id", ondelete="RESTRICT"), nullable=True),
        sa.Column("customer_code", sa.String(50), nullable=False),
        sa.Column("visit_time", sa.DateTime(timezone=True), nullable=False),
        sa.Column("confidence", sa.Float(), nullable=False, server_default="1"),
        sa.Column("status", sa.String(20), nullable=False, server_default="Known"),
        sa.Column("source", sa.String(30), nullable=False, server_default="operator"),
        sa.Column("idempotency_key", sa.String(128), nullable=True, unique=True),
        sa.Column("payload_hash", sa.String(64), nullable=True),
        sa.CheckConstraint("confidence >= 0 AND confidence <= 1", name="ck_customer_visits_confidence"),
        sa.CheckConstraint("status IN ('Known', 'Unknown')", name="ck_customer_visits_status"),
    )
    op.create_index("ix_customer_visits_customer_id", "customer_visits", ["customer_id"])
    op.create_index("ix_customer_visits_customer_code", "customer_visits", ["customer_code"])
    op.create_index("ix_customer_visits_customer_time", "customer_visits", ["customer_id", "visit_time"])
    op.create_index("ix_customer_visits_time", "customer_visits", ["visit_time"])
    op.create_table(
        "reviews",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("text", sa.Text(), nullable=False),
        sa.Column("sentiment", sa.String(20), nullable=False),
        sa.Column("confidence", sa.Float(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.CheckConstraint("confidence >= 0 AND confidence <= 1", name="ck_reviews_confidence"),
        sa.CheckConstraint("sentiment IN ('Positive', 'Negative', 'Neutral')", name="ck_reviews_sentiment"),
    )
    op.create_index("ix_reviews_created_at", "reviews", ["created_at"])
    op.create_table(
        "chat_logs",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("user_message", sa.Text(), nullable=False),
        sa.Column("bot_response", sa.Text(), nullable=False),
        sa.Column("intent", sa.String(50), nullable=False),
        sa.Column("confidence", sa.Float(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.CheckConstraint("confidence >= 0 AND confidence <= 1", name="ck_chat_logs_confidence"),
    )
    op.create_index("ix_chat_logs_created_at", "chat_logs", ["created_at"])
    op.create_table(
        "predictions",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("prediction_type", sa.String(50), nullable=False),
        sa.Column("category", sa.String(100), nullable=True),
        sa.Column("confidence", sa.Float(), nullable=False),
        sa.Column("model_component", sa.String(50), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.CheckConstraint("confidence >= 0 AND confidence <= 1", name="ck_predictions_confidence"),
        sa.CheckConstraint("prediction_type IN ('product_classification', 'sentiment_analysis', 'chatbot_intent')", name="ck_predictions_type"),
    )
    op.create_index("ix_predictions_type_created", "predictions", ["prediction_type", "created_at"])


def _adopt_legacy_schema() -> None:
    _assert_compatible_legacy(_table_names())
    with op.batch_alter_table("customers") as batch:
        batch.add_column(sa.Column("source", sa.String(30), nullable=False, server_default="operator"))
        batch.create_check_constraint("ck_customers_customer_code_length", "length(customer_code) BETWEEN 3 AND 50")
    with op.batch_alter_table("customer_visits") as batch:
        batch.add_column(sa.Column("source", sa.String(30), nullable=False, server_default="operator"))
        batch.add_column(sa.Column("idempotency_key", sa.String(128), nullable=True))
        batch.add_column(sa.Column("payload_hash", sa.String(64), nullable=True))
        batch.create_unique_constraint("uq_customer_visits_idempotency_key", ["idempotency_key"])
        batch.create_check_constraint("ck_customer_visits_confidence", "confidence >= 0 AND confidence <= 1")
        batch.create_check_constraint("ck_customer_visits_status", "status IN ('Known', 'Unknown')")
    with op.batch_alter_table("reviews") as batch:
        batch.create_check_constraint("ck_reviews_confidence", "confidence >= 0 AND confidence <= 1")
        batch.create_check_constraint("ck_reviews_sentiment", "sentiment IN ('Positive', 'Negative', 'Neutral')")
    with op.batch_alter_table("chat_logs") as batch:
        batch.create_check_constraint("ck_chat_logs_confidence", "confidence >= 0 AND confidence <= 1")
    with op.batch_alter_table("predictions") as batch:
        batch.add_column(sa.Column("model_component", sa.String(50), nullable=True))
        batch.create_check_constraint("ck_predictions_confidence", "confidence >= 0 AND confidence <= 1")
        batch.create_check_constraint("ck_predictions_type", "prediction_type IN ('product_classification', 'sentiment_analysis', 'chatbot_intent')")
    op.create_index("ix_customer_visits_customer_time", "customer_visits", ["customer_id", "visit_time"])
    op.create_index("ix_customer_visits_time", "customer_visits", ["visit_time"])
    op.create_index("ix_reviews_created_at", "reviews", ["created_at"])
    op.create_index("ix_chat_logs_created_at", "chat_logs", ["created_at"])
    op.create_index("ix_predictions_type_created", "predictions", ["prediction_type", "created_at"])


def upgrade() -> None:
    tables = _table_names() - {"alembic_version"}
    if not tables:
        _create_latest_schema()
    else:
        _adopt_legacy_schema()


def downgrade() -> None:
    raise RuntimeError("M1 downgrade is intentionally unsupported. Restore a verified database backup instead.")
