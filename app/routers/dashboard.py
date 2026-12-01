from datetime import UTC, datetime, time, timedelta
import logging
from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session
from sqlalchemy import func

from app.database import get_db, CustomerVisit, Review, PredictionLog
from app.security import require_operator
from app.models.schemas import DashboardStatsResponse, DailyVisitStat, MonthlyVisitStat, SentimentDistribution

logger = logging.getLogger("dashboard_router")

router = APIRouter(prefix="/dashboard", tags=["Dashboard & Analytics"], dependencies=[Depends(require_operator)])


@router.get(
    "/stats",
    response_model=DashboardStatsResponse,
    status_code=status.HTTP_200_OK,
    summary="Get aggregated dashboard stats, visit trends, and sentiment distribution",
)
def get_dashboard_stats(db: Session = Depends(get_db)):
    try:
        # Total visits and breakdown
        total_visits = db.query(CustomerVisit).count()
        returning_customers = db.query(CustomerVisit).filter(CustomerVisit.status == "Known").count()
        unknown_customers = db.query(CustomerVisit).filter(CustomerVisit.status == "Unknown").count()

        # Sentiment breakdown
        pos_reviews = db.query(Review).filter(Review.sentiment == "Positive").count()
        neg_reviews = db.query(Review).filter(Review.sentiment == "Negative").count()
        neu_reviews = db.query(Review).filter(Review.sentiment == "Neutral").count()

        # Daily visit trend (last 7 days)
        today = datetime.now(UTC).date()
        daily_stats: list[DailyVisitStat] = []
        for i in range(6, -1, -1):
            day_date = today - timedelta(days=i)
            day_start = datetime.combine(day_date, time.min)
            day_end = day_start + timedelta(days=1)

            day_total = db.query(CustomerVisit).filter(
                CustomerVisit.visit_time >= day_start, CustomerVisit.visit_time < day_end
            ).count()
            day_ret = db.query(CustomerVisit).filter(
                CustomerVisit.visit_time >= day_start, CustomerVisit.visit_time < day_end, CustomerVisit.status == "Known"
            ).count()
            day_unk = day_total - day_ret

            daily_stats.append(
                DailyVisitStat(
                    date=day_date.strftime("%b %d"),
                    visits=day_total,
                    returning=day_ret,
                    unknown=day_unk,
                )
            )

        # The database stores UTC timestamps without a timezone offset.
        monthly_stats = []
        month_start = datetime(today.year, today.month, 1)
        month_end = (month_start + timedelta(days=32)).replace(day=1)
        for _ in range(6):
            count = db.query(CustomerVisit).filter(
                CustomerVisit.visit_time >= month_start, CustomerVisit.visit_time < month_end
            ).count()
            monthly_stats.append(MonthlyVisitStat(month=month_start.strftime("%b"), visits=count))
            month_end = month_start
            month_start = (month_start - timedelta(days=1)).replace(day=1)
        monthly_stats.reverse()

        # Top product categories logged in prediction logs
        prod_logs = db.query(PredictionLog.category, func.count(PredictionLog.id))\
                      .filter(PredictionLog.prediction_type == "product_classification")\
                      .group_by(PredictionLog.category).all()

        top_categories = {cat: count for cat, count in prod_logs if cat is not None}

        return DashboardStatsResponse(
            total_visits=total_visits,
            returning_customers=returning_customers,
            unknown_customers=unknown_customers,
            positive_reviews=pos_reviews,
            negative_reviews=neg_reviews,
            neutral_reviews=neu_reviews,
            sentiment_distribution=SentimentDistribution(
                positive=pos_reviews,
                negative=neg_reviews,
                neutral=neu_reviews,
            ),
            daily_visits=daily_stats,
            monthly_visits=monthly_stats,
            top_product_categories=top_categories,
        )
    except Exception:
        logger.exception("Dashboard stats failed")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Dashboard stats failed.",
        )


@router.get(
    "/visits",
    status_code=status.HTTP_200_OK,
    summary="Get recent customer visits with pagination",
)
def get_recent_visits(
    limit: int = Query(20, ge=1, le=100),
    offset: int = Query(0, ge=0),
    db: Session = Depends(get_db),
):
    visits = db.query(CustomerVisit).order_by(CustomerVisit.visit_time.desc()).offset(offset).limit(limit).all()
    res = []
    for v in visits:
        res.append({
            "id": v.id,
            "customer_code": v.customer_code,
            "status": v.status,
            "confidence": v.confidence,
            "visit_time": v.visit_time.strftime("%Y-%m-%d %H:%M:%S"),
        })
    return {"total": len(res), "visits": res}


@router.get(
    "/reviews",
    status_code=status.HTTP_200_OK,
    summary="Get recent customer reviews",
)
def get_recent_reviews(
    limit: int = Query(20, ge=1, le=100),
    db: Session = Depends(get_db),
):
    reviews = db.query(Review).order_by(Review.created_at.desc()).limit(limit).all()
    res = []
    for r in reviews:
        res.append({
            "id": r.id,
            "text": r.text,
            "sentiment": r.sentiment,
            "confidence": r.confidence,
            "created_at": r.created_at.strftime("%Y-%m-%d %H:%M:%S"),
        })
    return {"total": len(res), "reviews": res}


@router.get(
    "/logs",
    status_code=status.HTTP_200_OK,
    summary="Get system prediction logs",
)
def get_prediction_logs(
    limit: int = Query(50, ge=1, le=200),
    db: Session = Depends(get_db),
):
    logs = db.query(PredictionLog).order_by(PredictionLog.created_at.desc()).limit(limit).all()
    res = []
    for l in logs:
        res.append({
            "id": l.id,
            "prediction_type": l.prediction_type,
            "category": l.category,
            "confidence": l.confidence,
            "created_at": l.created_at.strftime("%Y-%m-%d %H:%M:%S"),
        })
    return {"total": len(res), "logs": res}
