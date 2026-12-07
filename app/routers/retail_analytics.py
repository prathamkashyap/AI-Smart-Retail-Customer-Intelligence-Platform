from __future__ import annotations

from typing import Literal

from fastapi import APIRouter, Depends, Query
from sqlalchemy import case, func, select
from sqlalchemy.orm import Session

from app.database import RetailTransaction, get_db
from app.models.schemas import ApiModel
from app.security import require_operator

router = APIRouter(prefix="/retail-analytics", tags=["Operator Retail Analytics"],
                   dependencies=[Depends(require_operator)])

Granularity = Literal["daily", "weekly"]


class PeriodRevenue(ApiModel):
    period: str
    gross_revenue_gbp: float
    net_revenue_gbp: float
    lines: int


class RevenueTrendResponse(ApiModel):
    granularity: str
    currency: str = "GBP (nominal, not profit)"
    timezone: str = "Europe/London (naive local)"
    dataset: str = "UCI Online Retail II (UK online retailer, wholesale-heavy)"
    periods: list[PeriodRevenue]


class TopProduct(ApiModel):
    stock_code: str
    description: str | None
    revenue_gbp: float
    units: int
    lines: int


class TopProductsResponse(ApiModel):
    by: str
    currency: str = "GBP (nominal, not profit)"
    products: list[TopProduct]


class CountryStat(ApiModel):
    country: str | None
    revenue_gbp: float
    orders: int
    lines: int


class CountriesResponse(ApiModel):
    currency: str = "GBP (nominal, not profit)"
    countries: list[CountryStat]


class RepeatCustomerRateResponse(ApiModel):
    identified_customers: int
    repeat_customers: int
    repeat_rate: float | None
    null_customer_id_lines: int
    total_lines: int
    excluded_null_share: float | None
    note: str = "customer_id IS NULL lines excluded from customer-level denominators"


class RetailSummaryResponse(ApiModel):
    dataset: str = "UCI Online Retail II (UK online retailer, wholesale-heavy)"
    total_lines: int
    doc_type_counts: dict[str, int]
    min_invoice_ts: str | None
    max_invoice_ts: str | None
    null_customer_id_lines: int
    null_customer_id_share: float | None
    total_line_amount_gbp: float
    note: str = "Revenue is nominal GBP line totals, not profit."


def _period_expr(granularity: str, db: Session):
    if db.get_bind().dialect.name == "sqlite":
        if granularity == "weekly":
            return func.strftime("%Y-W%W", RetailTransaction.invoice_ts)
        return func.date(RetailTransaction.invoice_ts)
    if granularity == "weekly":
        return func.to_char(RetailTransaction.invoice_ts, 'IYYY-"W"IW')
    return func.to_char(RetailTransaction.invoice_ts, "YYYY-MM-DD")


@router.get("/summary", response_model=RetailSummaryResponse)
def retail_summary(db: Session = Depends(get_db)) -> RetailSummaryResponse:
    total = db.scalar(select(func.count()).select_from(RetailTransaction)) or 0
    types = dict(db.execute(
        select(RetailTransaction.doc_type, func.count()).group_by(RetailTransaction.doc_type)).all())
    nulls = db.scalar(select(func.count()).select_from(RetailTransaction)
                      .where(RetailTransaction.customer_id.is_(None))) or 0
    rng = db.execute(select(func.min(RetailTransaction.invoice_ts),
                            func.max(RetailTransaction.invoice_ts))).one()
    revenue = db.scalar(select(func.sum(RetailTransaction.line_amount))) or 0
    return RetailSummaryResponse(
        total_lines=total, doc_type_counts=types,
        min_invoice_ts=str(rng[0]) if rng[0] else None,
        max_invoice_ts=str(rng[1]) if rng[1] else None,
        null_customer_id_lines=nulls,
        null_customer_id_share=round(nulls / total, 4) if total else None,
        total_line_amount_gbp=float(revenue))


@router.get("/revenue-trend", response_model=RevenueTrendResponse)
def revenue_trend(granularity: Granularity = Query("weekly"),
                  db: Session = Depends(get_db)) -> RevenueTrendResponse:
    period = _period_expr(granularity, db)
    gross = func.sum(case((RetailTransaction.doc_type == "sale",
                           RetailTransaction.line_amount), else_=0))
    net = func.sum(RetailTransaction.line_amount)
    rows = db.execute(
        select(period.label("p"), gross.label("g"), net.label("n"),
               func.count().label("lines"))
        .group_by("p").order_by("p")).all()
    return RevenueTrendResponse(
        granularity=granularity,
        periods=[PeriodRevenue(period=str(r.p), gross_revenue_gbp=float(r.g or 0),
                               net_revenue_gbp=float(r.n or 0), lines=int(r.lines))
                 for r in rows])


@router.get("/top-products", response_model=TopProductsResponse)
def top_products(by: Literal["revenue", "units"] = Query("revenue"),
                 limit: int = Query(20, ge=1, le=200),
                 db: Session = Depends(get_db)) -> TopProductsResponse:
    metric = (func.sum(RetailTransaction.line_amount) if by == "revenue"
              else func.sum(RetailTransaction.quantity))
    rows = db.execute(
        select(RetailTransaction.stock_code,
               func.max(RetailTransaction.description).label("description"),
               func.sum(RetailTransaction.line_amount).label("revenue"),
               func.sum(RetailTransaction.quantity).label("units"),
               func.count().label("lines"), metric.label("m"))
        .group_by(RetailTransaction.stock_code)
        .order_by(metric.desc()).limit(limit)).all()
    return TopProductsResponse(
        by=by,
        products=[TopProduct(stock_code=r.stock_code, description=r.description,
                             revenue_gbp=float(r.revenue or 0), units=int(r.units or 0),
                             lines=int(r.lines)) for r in rows])


@router.get("/countries", response_model=CountriesResponse)
def countries(db: Session = Depends(get_db)) -> CountriesResponse:
    rows = db.execute(
        select(RetailTransaction.country,
               func.sum(RetailTransaction.line_amount).label("revenue"),
               func.count(func.distinct(RetailTransaction.invoice_no)).label("orders"),
               func.count().label("lines"))
        .group_by(RetailTransaction.country)
        .order_by(func.sum(RetailTransaction.line_amount).desc())).all()
    return CountriesResponse(countries=[
        CountryStat(country=r.country, revenue_gbp=float(r.revenue or 0),
                    orders=int(r.orders or 0), lines=int(r.lines)) for r in rows])


class RfmResponse(ApiModel):
    dataset: str = "UCI Online Retail II (UK online retailer, wholesale-heavy)"
    note: str = "Revenue is nominal GBP, not profit. Aggregates only — no customer-level rows."
    meta: dict
    quintile_segments: dict
    kmeans: dict


@router.get("/rfm-segmentation", response_model=RfmResponse)
def rfm_segmentation(refresh: bool = Query(False), db: Session = Depends(get_db)) -> RfmResponse:
    from app.services import retail_cache, retail_segmentation as seg

    def _compute() -> dict:
        df, meta = seg.compute_rfm(db)
        return {
            "meta": meta,
            "quintile_segments": seg.rfm_quintile_segments(df),
            "kmeans": seg.kmeans_comparison(df),
        }

    payload = retail_cache.get_or_compute(db, "rfm_segmentation", _compute, refresh=refresh)
    return RfmResponse(**payload)


class BasketRulesResponse(ApiModel):
    dataset: str = "UCI Online Retail II (UK online retailer, wholesale-heavy)"
    note: str = ("Sale invoices only; baskets = distinct stock codes per invoice. "
                 "Association rules show co-occurrence, not causation.")
    split: dict
    rules: dict
    holdout_stability: dict


class RecommendationEvalResponse(ApiModel):
    dataset: str = "UCI Online Retail II (UK online retailer, wholesale-heavy)"
    note: str = "Aggregates only — no customer-level rows or customer IDs."
    split: dict
    eval: dict


@router.get("/basket-rules", response_model=BasketRulesResponse)
def basket_rules(refresh: bool = Query(False), db: Session = Depends(get_db)) -> BasketRulesResponse:
    from app.services import retail_basket as bk, retail_cache

    def _compute() -> dict:
        params = bk.HoldoutParams()
        df = bk.load_sale_lines(db)
        train, holdout, meta = bk.chronological_split(df)
        train_baskets = bk.invoice_baskets(train)
        rules = bk.apriori_rules(train_baskets, len(train_baskets), params)
        holdout_baskets = bk.invoice_baskets(holdout)
        stability = bk.holdout_rule_stability(rules["rules"], holdout_baskets)
        return {"split": meta, "rules": rules, "holdout_stability": stability}

    payload = retail_cache.get_or_compute(db, "basket_rules", _compute, refresh=refresh)
    return BasketRulesResponse(**payload)


@router.get("/recommendation-eval", response_model=RecommendationEvalResponse)
def recommendation_eval(refresh: bool = Query(False), db: Session = Depends(get_db)) -> RecommendationEvalResponse:
    from app.services import retail_basket as bk, retail_cache

    def _compute() -> dict:
        df = bk.load_sale_lines(db)
        train, holdout, meta = bk.chronological_split(df)
        ev = bk.recommendation_eval(train, holdout, bk.HoldoutParams())
        return {"split": meta, "eval": ev}

    payload = retail_cache.get_or_compute(db, "recommendation_eval", _compute, refresh=refresh)
    return RecommendationEvalResponse(**payload)


class DemandForecastResponse(ApiModel):
    dataset: str = "UCI Online Retail II (UK online retailer, wholesale-heavy)"
    note: str = ("Weekly units by ISO week (Europe/London) from sale invoices; "
                 "revenue is nominal GBP, not profit. ~2 years of data = one "
                 "yearly seasonality repeat; yearly patterns barely estimable.")
    result: dict


@router.get("/demand-forecast", response_model=DemandForecastResponse)
def demand_forecast(refresh: bool = Query(False), db: Session = Depends(get_db)) -> DemandForecastResponse:
    from app.services import retail_cache, retail_forecast as fc

    payload = retail_cache.get_or_compute(
        db,
        "demand_forecast",
        lambda: {"result": fc.run_demand_forecast(db)},
        refresh=refresh,
    )
    return DemandForecastResponse(**payload)


@router.get("/repeat-customer-rate", response_model=RepeatCustomerRateResponse)
def repeat_customer_rate(db: Session = Depends(get_db)) -> RepeatCustomerRateResponse:
    total = db.scalar(select(func.count()).select_from(RetailTransaction)) or 0
    nulls = db.scalar(select(func.count()).select_from(RetailTransaction)
                      .where(RetailTransaction.customer_id.is_(None))) or 0
    identified = db.scalar(select(func.count(func.distinct(RetailTransaction.customer_id)))
                           .where(RetailTransaction.customer_id.is_not(None))) or 0
    repeat = db.scalar(
        select(func.count()).select_from(
            select(RetailTransaction.customer_id)
            .where(RetailTransaction.customer_id.is_not(None))
            .group_by(RetailTransaction.customer_id)
            .having(func.count(func.distinct(RetailTransaction.invoice_no)) >= 2)
            .subquery())) or 0
    return RepeatCustomerRateResponse(
        identified_customers=identified, repeat_customers=repeat,
        repeat_rate=round(repeat / identified, 4) if identified else None,
        null_customer_id_lines=nulls, total_lines=total,
        excluded_null_share=round(nulls / total, 4) if total else None)
