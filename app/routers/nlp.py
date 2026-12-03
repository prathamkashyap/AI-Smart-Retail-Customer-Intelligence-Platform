from __future__ import annotations

import logging

import anyio
from fastapi import APIRouter, Depends, HTTPException, status

from app.inference import inference_executor
from app.models.schemas import SentimentRequest, SentimentResponse
from app.persistence import record_sentiment
from app.pipeline import pipeline
from app.security import enforce_public_inference_rate_limit, has_operator_access
from app.services.nlp_service import nlp_service

logger = logging.getLogger("nlp_router")
router = APIRouter(tags=["Natural Language Processing"])


@router.post("/analyze-sentiment", response_model=SentimentResponse, summary="Analyze customer review sentiment")
async def analyze_sentiment(
    payload: SentimentRequest,
    authorized: bool = Depends(has_operator_access),
    _rate_limit: None = Depends(enforce_public_inference_rate_limit),
) -> SentimentResponse:
    try:
        result = await inference_executor.run(
            nlp_service.analyze_sentiment,
            payload.text,
            pipeline.sentiment_model,
            pipeline.sentiment_vectorizer,
        )
        response = SentimentResponse.model_validate(result)
        if authorized:
            await anyio.to_thread.run_sync(record_sentiment, payload.text, response.sentiment, response.confidence)
        return response
    except HTTPException:
        raise
    except Exception:
        logger.exception("Sentiment inference failed")
        raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail="Sentiment model unavailable.")
