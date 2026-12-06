from __future__ import annotations

from collections.abc import Generator
from datetime import UTC, datetime
from hashlib import sha256
import json
from typing import Any

from sqlalchemy import (
    CheckConstraint,
    Column,
    DateTime,
    Float,
    ForeignKey,
    Index,
    Integer,
    Numeric,
    String,
    Text,
    UniqueConstraint,
    create_engine,
    event,
    inspect,
    text,
)
from sqlalchemy.engine import Engine
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import declarative_base, relationship, sessionmaker

from app.config import settings

Base = declarative_base()


def utc_now() -> datetime:
    return datetime.now(UTC)


def make_engine(database_url: str) -> Engine:
    options: dict[str, Any] = {"hide_parameters": True, "pool_pre_ping": True}
    if database_url.startswith("sqlite"):
        options["connect_args"] = {"check_same_thread": False}
    else:
        options.update({"pool_size": 5, "max_overflow": 2, "pool_timeout": 10})
    database_engine = create_engine(database_url, **options)
    if database_url.startswith("sqlite"):
        @event.listens_for(database_engine, "connect")
        def enable_sqlite_foreign_keys(dbapi_connection, _connection_record) -> None:
            cursor = dbapi_connection.cursor()
            cursor.execute("PRAGMA foreign_keys=ON")
            cursor.close()
    return database_engine


engine = make_engine(settings.DATABASE_URL)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, expire_on_commit=False, bind=engine)


def configure_database(database_url: str) -> Engine:
    """Replace the process-local bind for tests and one-process maintenance commands."""
    global engine, SessionLocal
    engine.dispose()
    engine = make_engine(database_url)
    SessionLocal = sessionmaker(autocommit=False, autoflush=False, expire_on_commit=False, bind=engine)
    return engine


def new_session():
    return SessionLocal()


class Customer(Base):
    __tablename__ = "customers"
    __table_args__ = (
        CheckConstraint("length(customer_code) BETWEEN 3 AND 50", name="ck_customers_customer_code_length"),
    )

    id = Column(Integer, primary_key=True)
    customer_code = Column(String(50), unique=True, nullable=False, index=True)
    name = Column(String(100), nullable=False)
    source = Column(String(30), nullable=False, default="operator")
    created_at = Column(DateTime(timezone=True), nullable=False, default=utc_now)

    visits = relationship("CustomerVisit", back_populates="customer")


class CustomerVisit(Base):
    __tablename__ = "customer_visits"
    __table_args__ = (
        CheckConstraint("confidence >= 0 AND confidence <= 1", name="ck_customer_visits_confidence"),
        CheckConstraint("status IN ('Known', 'Unknown')", name="ck_customer_visits_status"),
        Index("ix_customer_visits_customer_time", "customer_id", "visit_time"),
        Index("ix_customer_visits_time", "visit_time"),
    )

    id = Column(Integer, primary_key=True)
    customer_id = Column(Integer, ForeignKey("customers.id", ondelete="RESTRICT"), nullable=True, index=True)
    customer_code = Column(String(50), nullable=False, index=True)
    visit_time = Column(DateTime(timezone=True), nullable=False, default=utc_now)
    confidence = Column(Float, nullable=False, default=1.0)
    status = Column(String(20), nullable=False, default="Known")
    source = Column(String(30), nullable=False, default="operator")
    idempotency_key = Column(String(128), unique=True, nullable=True)
    payload_hash = Column(String(64), nullable=True)

    customer = relationship("Customer", back_populates="visits")


class Review(Base):
    __tablename__ = "reviews"
    __table_args__ = (
        CheckConstraint("confidence >= 0 AND confidence <= 1", name="ck_reviews_confidence"),
        CheckConstraint("sentiment IN ('Positive', 'Negative', 'Neutral')", name="ck_reviews_sentiment"),
        Index("ix_reviews_created_at", "created_at"),
    )

    id = Column(Integer, primary_key=True)
    text = Column(Text, nullable=False)
    sentiment = Column(String(20), nullable=False)
    confidence = Column(Float, nullable=False)
    created_at = Column(DateTime(timezone=True), nullable=False, default=utc_now)


class ChatLog(Base):
    __tablename__ = "chat_logs"
    __table_args__ = (
        CheckConstraint("confidence >= 0 AND confidence <= 1", name="ck_chat_logs_confidence"),
        Index("ix_chat_logs_created_at", "created_at"),
    )

    id = Column(Integer, primary_key=True)
    user_message = Column(Text, nullable=False)
    bot_response = Column(Text, nullable=False)
    intent = Column(String(50), nullable=False)
    confidence = Column(Float, nullable=False)
    created_at = Column(DateTime(timezone=True), nullable=False, default=utc_now)


class PredictionLog(Base):
    __tablename__ = "predictions"
    __table_args__ = (
        CheckConstraint("confidence >= 0 AND confidence <= 1", name="ck_predictions_confidence"),
        CheckConstraint(
            "prediction_type IN ('product_classification', 'sentiment_analysis', 'chatbot_intent')",
            name="ck_predictions_type",
        ),
        Index("ix_predictions_type_created", "prediction_type", "created_at"),
    )

    id = Column(Integer, primary_key=True)
    prediction_type = Column(String(50), nullable=False)
    category = Column(String(100), nullable=True)
    confidence = Column(Float, nullable=False)
    model_component = Column(String(50), nullable=True)
    created_at = Column(DateTime(timezone=True), nullable=False, default=utc_now)


class RetailTransaction(Base):
    """One row per UCI Online Retail II source line.

    UCI Online Retail II (UK online retailer, wholesale-heavy) — CC BY 4.0.
    Grain: (invoice_no, stock_code, row_index); row_index preserves genuine
    duplicate source lines. invoice_ts is naive Europe/London local time.
    Revenue here is nominal GBP line totals — it is NOT profit.
    """

    __tablename__ = "retail_transactions"
    __table_args__ = (
        CheckConstraint("doc_type IN ('sale', 'return', 'adjustment')", name="ck_retail_txn_doc_type"),
        CheckConstraint("quantity != 0", name="ck_retail_txn_quantity"),
        UniqueConstraint("invoice_no", "stock_code", "row_index", name="uq_retail_txn_natural"),
        Index("ix_retail_txn_invoice_ts", "invoice_ts"),
        Index("ix_retail_txn_stock_code", "stock_code"),
        Index("ix_retail_txn_customer", "customer_id"),
    )

    id = Column(Integer, primary_key=True)
    invoice_no = Column(String(20), nullable=False)
    stock_code = Column(String(50), nullable=False)
    row_index = Column(Integer, nullable=False)
    description = Column(Text, nullable=True)
    quantity = Column(Integer, nullable=False)
    unit_price = Column(Numeric(12, 2), nullable=False)
    line_amount = Column(Numeric(14, 2), nullable=False)
    invoice_ts = Column(DateTime, nullable=False)
    customer_id = Column(String(20), nullable=True)
    country = Column(String(100), nullable=True)
    doc_type = Column(String(10), nullable=False, default="sale")
    source = Column(String(30), nullable=False, default="uci_online_retail_ii")


class RetailProduct(Base):
    __tablename__ = "retail_products"

    stock_code = Column(String(50), primary_key=True)
    description = Column(Text, nullable=True)
    n_lines = Column(Integer, nullable=False, default=0)


class RetailCustomer(Base):
    __tablename__ = "retail_customers"

    customer_id = Column(String(20), primary_key=True)
    first_invoice_ts = Column(DateTime, nullable=True)
    last_invoice_ts = Column(DateTime, nullable=True)
    n_invoices = Column(Integer, nullable=False, default=0)


def canonical_payload_hash(payload: dict[str, Any]) -> str:
    encoded = json.dumps(payload, sort_keys=True, separators=(",", ":"), default=str).encode("utf-8")
    return sha256(encoded).hexdigest()


def get_db() -> Generator:
    db = new_session()
    try:
        yield db
    except SQLAlchemyError:
        db.rollback()
        raise
    finally:
        db.close()


def schema_revision(active_engine: Engine | None = None) -> str | None:
    active_engine = active_engine or engine
    inspector = inspect(active_engine)
    if "alembic_version" not in inspector.get_table_names():
        return None
    with active_engine.connect() as connection:
        return connection.execute(text("SELECT version_num FROM alembic_version")).scalar_one_or_none()
