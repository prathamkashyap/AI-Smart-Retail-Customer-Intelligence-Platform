import logging
from fastapi import APIRouter, HTTPException, Depends, status
from sqlalchemy.orm import Session

from app.database import get_db, Review, PredictionLog
from app.pipeline import pipeline
from app.security import has_operator_access
from app.services.nlp_service import nlp_service
from app.models.schemas import SentimentRequest, SentimentResponse

logger = logging.getLogger("nlp_router")

router = APIRouter(prefix="", tags=["Natural Language Processing"])


@router.post(
    "/analyze-sentiment",
    response_model=SentimentResponse,
    status_code=status.HTTP_200_OK,
    summary="Analyze customer review sentiment (Positive, Negative, Neutral)",
)
def analyze_sentiment(
    payload: SentimentRequest,
    authorized: bool = Depends(has_operator_access),
    db: Session = Depends(get_db),
):
    if not payload.text or not payload.text.strip():
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Text field cannot be empty.",
        )

    try:
        res = nlp_service.analyze_sentiment(
            payload.text,
            model=pipeline.sentiment_model,
            vectorizer=pipeline.sentiment_vectorizer,
        )

        if authorized:
            db.add(Review(text=payload.text, sentiment=res["sentiment"], confidence=res["confidence"]))
            db.add(PredictionLog(
                prediction_type="sentiment_analysis",
                category=res["sentiment"],
                confidence=res["confidence"],
            ))
            db.commit()

        return res
    except Exception:
        logger.exception("Sentiment analysis failed")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Sentiment analysis failed.",
        )
