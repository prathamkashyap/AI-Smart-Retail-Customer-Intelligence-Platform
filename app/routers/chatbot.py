from __future__ import annotations

import logging

import anyio
from fastapi import APIRouter, Depends, HTTPException, status

from app.inference import inference_executor
from app.models.schemas import ChatbotRequest, ChatbotResponse
from app.persistence import record_chat
from app.pipeline import pipeline
from app.security import enforce_public_inference_rate_limit, has_operator_access
from app.services.chatbot_service import chatbot_service

logger = logging.getLogger("chatbot_router")
router = APIRouter(tags=["Chatbot"])


@router.post("/chatbot", response_model=ChatbotResponse, summary="Use the fictional-store FAQ demo")
async def chatbot_endpoint(
    payload: ChatbotRequest,
    authorized: bool = Depends(has_operator_access),
    _rate_limit: None = Depends(enforce_public_inference_rate_limit),
) -> ChatbotResponse:
    try:
        result = await inference_executor.run(
            chatbot_service.generate_response,
            payload.message,
            pipeline.chatbot_model,
            pipeline.chatbot_vectorizer,
        )
        response = ChatbotResponse.model_validate(result)
        if authorized:
            await anyio.to_thread.run_sync(
                record_chat, payload.message, response.bot_response, response.intent, response.confidence
            )
        return response
    except HTTPException:
        raise
    except Exception:
        logger.exception("Chatbot inference failed")
        raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail="Chatbot model unavailable.")
