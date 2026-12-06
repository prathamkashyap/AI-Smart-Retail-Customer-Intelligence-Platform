#!/usr/bin/env python3
"""Load UCI Online Retail II (CC BY 4.0) into retail_* tables.

UK online/wholesale retailer dataset — NOT this app's store, NOT joined to
ABO or Amazon reviews. Revenue = nominal GBP line totals, not profit.
invoice_ts is naive Europe/London local time. Idempotent via the natural
key (invoice_no, stock_code, row_index) with ON CONFLICT DO NOTHING.

Usage:
  python scripts/load_online_retail_ii.py --xlsx <path> [--database-url URL]
  python scripts/load_online_retail_ii.py --xlsx <path> --stats-only
"""
import argparse
import os
import sys

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

import pandas as pd
from sqlalchemy import func, select
from sqlalchemy.dialects.postgresql import insert as pg_insert
from sqlalchemy.dialects.sqlite import insert as sqlite_insert

from app.config import settings
from app.database import RetailCustomer, RetailProduct, RetailTransaction, configure_database, new_session

# 12 bound columns per row; SQLite caps bound variables (~32k), so keep
# chunks small enough for both SQLite and PostgreSQL.
CHUNK = 2000


def doc_type_of(invoice_no: str) -> str:
    head = str(invoice_no).strip().upper()[:1]
    if head == "C":
        return "return"
    if head == "A":
        return "adjustment"
    return "sale"


def read_source(path: str) -> pd.DataFrame:
    xl = pd.ExcelFile(path)
    frames = []
    for sheet in xl.sheet_names:
        df = pd.read_excel(path, sheet_name=sheet)
        frames.append(df)
    df = pd.concat(frames, ignore_index=True)
    df.columns = [c.strip() for c in df.columns]
    df = df.rename(columns={"Invoice": "invoice_no", "StockCode": "stock_code",
                            "Description": "description", "Quantity": "quantity",
                            "InvoiceDate": "invoice_ts", "Price": "unit_price",
                            "Customer ID": "customer_id", "Country": "country"})
    return df


def iter_rows(df: pd.DataFrame):
    inv = df["invoice_no"].astype(str)
    for i, r in enumerate(df.itertuples(index=False)):
        qty = int(r.quantity)
        price = float(r.unit_price)
        cid = r.customer_id
        yield {
            "invoice_no": str(r.invoice_no).strip(),
            "stock_code": str(r.stock_code).strip(),
            "row_index": i,
            "description": None if pd.isna(r.description) else str(r.description),
            "quantity": qty,
            "unit_price": round(price, 2),
            "line_amount": round(qty * price, 2),
            "invoice_ts": pd.Timestamp(r.invoice_ts).to_pydatetime(),
            "customer_id": None if pd.isna(cid) else str(int(cid)),
            "country": None if pd.isna(r.country) else str(r.country).strip(),
            "doc_type": doc_type_of(str(r.invoice_no)),
        }


def load(db_url: str, xlsx: str) -> dict:
    configure_database(db_url)
    df = read_source(xlsx)
    n_rows = len(df)
    inserted = 0
    with new_session() as session:
        dialect = session.get_bind().dialect.name
        insert_fn = pg_insert if dialect == "postgresql" else sqlite_insert
        for start in range(0, n_rows, CHUNK):
            chunk = list(iter_rows(df.iloc[start:start + CHUNK]))
            stmt = insert_fn(RetailTransaction.__table__).values(chunk).on_conflict_do_nothing(
                index_elements=["invoice_no", "stock_code", "row_index"])
            result = session.execute(stmt)
            inserted += result.rowcount if result.rowcount and result.rowcount > 0 else 0
            session.commit()
            print(f"loaded {min(start + CHUNK, n_rows)}/{n_rows}", flush=True)

        # Rebuild product/customer dims idempotently.
        session.execute(RetailProduct.__table__.delete())
        session.execute(RetailCustomer.__table__.delete())
        session.execute(RetailProduct.__table__.insert().from_select(
            ["stock_code", "description", "n_lines"],
            select(RetailTransaction.stock_code,
                   func.max(RetailTransaction.description),
                   func.count()).group_by(RetailTransaction.stock_code)))
        cust = (select(RetailTransaction.customer_id.label("customer_id"),
                       func.min(RetailTransaction.invoice_ts).label("first_invoice_ts"),
                       func.max(RetailTransaction.invoice_ts).label("last_invoice_ts"),
                       func.count(func.distinct(RetailTransaction.invoice_no)).label("n_invoices"))
                .where(RetailTransaction.customer_id.is_not(None))
                .group_by(RetailTransaction.customer_id))
        session.execute(RetailCustomer.__table__.insert().from_select(
            ["customer_id", "first_invoice_ts", "last_invoice_ts", "n_invoices"], cust))
        session.commit()
    return {"source_rows": n_rows, "new_rows": inserted}


def stats(db_url: str) -> dict:
    configure_database(db_url)
    with new_session() as session:
        total = session.scalar(select(func.count()).select_from(RetailTransaction)) or 0
        by_type = dict(session.execute(
            select(RetailTransaction.doc_type, func.count()).group_by(RetailTransaction.doc_type)).all())
        null_cust = session.scalar(select(func.count()).select_from(RetailTransaction)
                                   .where(RetailTransaction.customer_id.is_(None))) or 0
        rng = session.execute(select(func.min(RetailTransaction.invoice_ts),
                                     func.max(RetailTransaction.invoice_ts))).one()
        revenue = session.scalar(select(func.sum(RetailTransaction.line_amount))) or 0
    return {"rows": total, "doc_type": by_type, "null_customer_id": null_cust,
            "null_customer_share": round(null_cust / total, 4) if total else None,
            "min_ts": str(rng[0]), "max_ts": str(rng[1]),
            "total_line_amount_gbp": float(revenue)}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--xlsx", required=True)
    ap.add_argument("--database-url", default=settings.DATABASE_URL)
    ap.add_argument("--stats-only", action="store_true")
    a = ap.parse_args()
    if a.stats_only:
        print(stats(a.database_url))
    else:
        print(load(a.database_url, a.xlsx))


if __name__ == "__main__":
    main()
