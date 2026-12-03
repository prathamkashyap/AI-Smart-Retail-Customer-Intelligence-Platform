from __future__ import annotations

from datetime import UTC, datetime, time, timedelta
from typing import Annotated

from fastapi import APIRouter, Depends, Query
from sqlalchemy import distinct, func
from sqlalchemy.orm import Session

from app.database import CustomerVisit, PredictionLog, Review, get_db
from app.errors import ApiError
from app.models.schemas import DashboardStatsResponse, DailyVisitStat, MonthlyVisitStat, PageMeta, PeriodChange, PredictionLogItem, PredictionLogsPage, ReviewItem, ReviewsPage, SentimentDistribution, VisitItem, VisitsPage
from app.security import require_operator

router = APIRouter(prefix="/dashboard", tags=["Operator Analytics"], dependencies=[Depends(require_operator)])
MAX_RANGE_DAYS = 366


def _normalize_range(start: datetime | None, end: datetime | None) -> tuple[datetime, datetime]:
    now = datetime.now(UTC)
    normalized_end = (end or now).astimezone(UTC) if (end or now).tzinfo else None
    normalized_start = (start or normalized_end - timedelta(days=30)).astimezone(UTC) if (start or normalized_end).tzinfo else None
    if normalized_start is None or normalized_end is None:
        raise ApiError(422, "timezone_required", "Date filters must include a UTC offset.")
    if normalized_start >= normalized_end:
        raise ApiError(422, "invalid_date_range", "start must be earlier than end.")
    if normalized_end - normalized_start > timedelta(days=MAX_RANGE_DAYS):
        raise ApiError(422, "date_range_too_large", "Date range exceeds 366 days.")
    return normalized_start, normalized_end


def _count_visits(db: Session, start: datetime, end: datetime) -> int:
    return db.query(func.count(CustomerVisit.id)).filter(CustomerVisit.visit_time >= start, CustomerVisit.visit_time < end).scalar() or 0


def _returning_count(db: Session, start: datetime, end: datetime) -> int:
    customers = (
        db.query(CustomerVisit.customer_id)
        .filter(CustomerVisit.customer_id.is_not(None), CustomerVisit.visit_time >= start, CustomerVisit.visit_time < end)
        .group_by(CustomerVisit.customer_id)
        .having(func.count(CustomerVisit.id) >= 2)
        .subquery()
    )
    return db.query(func.count()).select_from(customers).scalar() or 0


def _utc_day(db: Session):
    """Return a portable UTC calendar-day grouping expression."""
    if db.get_bind().dialect.name == "sqlite":
        # SQLite's date() applies the host local zone to ISO values near midnight.
        return func.substr(CustomerVisit.visit_time, 1, 10)
    return func.to_char(func.timezone("UTC", CustomerVisit.visit_time), "YYYY-MM-DD")


@router.get("/stats", response_model=DashboardStatsResponse, summary="Aggregate persisted operator events")
def get_dashboard_stats(
    start: datetime | None = Query(default=None),
    end: datetime | None = Query(default=None),
    db: Session = Depends(get_db),
) -> DashboardStatsResponse:
    start, end = _normalize_range(start, end)
    visit_filter = (CustomerVisit.visit_time >= start, CustomerVisit.visit_time < end)
    total_visits = _count_visits(db, start, end)
    unique_customers = db.query(func.count(distinct(CustomerVisit.customer_id))).filter(*visit_filter, CustomerVisit.customer_id.is_not(None)).scalar() or 0
    returning_customers = _returning_count(db, start, end)
    unknown_customers = db.query(func.count(CustomerVisit.id)).filter(*visit_filter, CustomerVisit.status == "Unknown").scalar() or 0
    duration = end - start
    previous_visits = _count_visits(db, start - duration, start)
    percent = None if previous_visits == 0 else round((total_visits - previous_visits) / previous_visits * 100, 2)

    review_counts = dict(
        db.query(Review.sentiment, func.count(Review.id))
        .filter(Review.created_at >= start, Review.created_at < end)
        .group_by(Review.sentiment)
        .all()
    )
    product_distribution = dict(
        db.query(PredictionLog.category, func.count(PredictionLog.id))
        .filter(PredictionLog.prediction_type == "product_classification", PredictionLog.created_at >= start, PredictionLog.created_at < end)
        .group_by(PredictionLog.category)
        .all()
    )

    day = _utc_day(db)
    grouped_daily = {
        str(row[0]): (row[1], row[2]) for row in db.query(
            day,
            func.count(CustomerVisit.id),
            func.count(distinct(CustomerVisit.customer_id)),
        )
        .filter(*visit_filter)
        .group_by(day)
        .all()
    }
    daily_repeaters = (
        db.query(day.label("day"), CustomerVisit.customer_id.label("customer_id"))
        .filter(*visit_filter, CustomerVisit.customer_id.is_not(None))
        .group_by(day, CustomerVisit.customer_id)
        .having(func.count(CustomerVisit.id) >= 2)
        .subquery()
    )
    returning_daily = {
        str(row[0]): row[1]
        for row in db.query(daily_repeaters.c.day, func.count(daily_repeaters.c.customer_id))
        .group_by(daily_repeaters.c.day)
        .all()
    }
    daily_visits: list[DailyVisitStat] = []
    cursor = start.date()
    while cursor < end.date() or (cursor == end.date() and end.time() != time.min):
        key = cursor.isoformat()
        count, unique = grouped_daily.get(key, (0, 0))
        daily_visits.append(DailyVisitStat(date=key, visits=count, unique_customers=unique, returning_customers=returning_daily.get(key, 0)))
        cursor += timedelta(days=1)

    monthly: dict[str, list[int]] = {}
    for item in daily_visits:
        key = item.date[:7]
        monthly.setdefault(key, [0, 0])
        monthly[key][0] += item.visits
        monthly[key][1] += item.unique_customers
    monthly_visits = [MonthlyVisitStat(month=month, visits=values[0], unique_customers=values[1]) for month, values in monthly.items()]

    return DashboardStatsResponse(
        range_start=start,
        range_end=end,
        total_visits=total_visits,
        unique_customers=unique_customers,
        returning_customers=returning_customers,
        unknown_customers=unknown_customers,
        period_change=PeriodChange(current=total_visits, previous=previous_visits, percent=percent),
        positive_reviews=review_counts.get("Positive", 0),
        negative_reviews=review_counts.get("Negative", 0),
        neutral_reviews=review_counts.get("Neutral", 0),
        sentiment_distribution=SentimentDistribution(
            positive=review_counts.get("Positive", 0),
            negative=review_counts.get("Negative", 0),
            neutral=review_counts.get("Neutral", 0),
        ),
        daily_visits=daily_visits,
        monthly_visits=monthly_visits,
        top_product_categories={category: count for category, count in product_distribution.items() if category is not None},
    )


@router.get("/visits", response_model=VisitsPage, summary="List visits in deterministic order")
def get_recent_visits(
    limit: Annotated[int, Query(ge=1, le=100)] = 20,
    offset: Annotated[int, Query(ge=0)] = 0,
    start: datetime | None = Query(default=None),
    end: datetime | None = Query(default=None),
    db: Session = Depends(get_db),
) -> VisitsPage:
    start, end = _normalize_range(start, end)
    query = db.query(CustomerVisit).filter(CustomerVisit.visit_time >= start, CustomerVisit.visit_time < end)
    total = query.count()
    rows = query.order_by(CustomerVisit.visit_time.desc(), CustomerVisit.id.desc()).offset(offset).limit(limit).all()
    return VisitsPage(
        items=[VisitItem(id=row.id, customer_code=row.customer_code, status=row.status, confidence=row.confidence, visit_time=row.visit_time) for row in rows],
        page=PageMeta(limit=limit, offset=offset, total=total),
    )


@router.get("/logs", response_model=PredictionLogsPage, summary="List persisted prediction metadata")
def get_prediction_logs(
    limit: Annotated[int, Query(ge=1, le=200)] = 50,
    offset: Annotated[int, Query(ge=0)] = 0,
    start: datetime | None = Query(default=None),
    end: datetime | None = Query(default=None),
    db: Session = Depends(get_db),
) -> PredictionLogsPage:
    start, end = _normalize_range(start, end)
    query = db.query(PredictionLog).filter(PredictionLog.created_at >= start, PredictionLog.created_at < end)
    total = query.count()
    rows = query.order_by(PredictionLog.created_at.desc(), PredictionLog.id.desc()).offset(offset).limit(limit).all()
    return PredictionLogsPage(
        items=[PredictionLogItem(id=row.id, prediction_type=row.prediction_type, category=row.category, confidence=row.confidence, model_component=row.model_component, created_at=row.created_at) for row in rows],
        page=PageMeta(limit=limit, offset=offset, total=total),
    )


@router.get("/reviews", response_model=ReviewsPage, summary="List stored operator-authorized reviews")
def get_reviews(
    limit: Annotated[int, Query(ge=1, le=200)] = 50,
    offset: Annotated[int, Query(ge=0)] = 0,
    start: datetime | None = Query(default=None),
    end: datetime | None = Query(default=None),
    db: Session = Depends(get_db),
) -> ReviewsPage:
    start, end = _normalize_range(start, end)
    query = db.query(Review).filter(Review.created_at >= start, Review.created_at < end)
    total = query.count()
    rows = query.order_by(Review.created_at.desc(), Review.id.desc()).offset(offset).limit(limit).all()
    return ReviewsPage(
        reviews=[ReviewItem(id=row.id, text=row.text, sentiment=row.sentiment, confidence=row.confidence, created_at=row.created_at) for row in rows],
        page=PageMeta(limit=limit, offset=offset, total=total),
    )
