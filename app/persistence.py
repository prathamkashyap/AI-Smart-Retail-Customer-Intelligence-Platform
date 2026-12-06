from __future__ import annotations

from app.database import ChatLog, PredictionLog, Review, new_session


def record_sentiment(text: str, sentiment: str, confidence: float) -> None:
    with new_session() as session, session.begin():
        session.add(Review(text=text, sentiment=sentiment, confidence=confidence))
        session.add(PredictionLog(
            prediction_type="sentiment_analysis",
            category=sentiment,
            confidence=confidence,
            model_component="sentiment_model",
        ))


def record_chat(message: str, response: str, intent: str, confidence: float) -> None:
    with new_session() as session, session.begin():
        session.add(ChatLog(user_message=message, bot_response=response, intent=intent, confidence=confidence))
        session.add(PredictionLog(
            prediction_type="chatbot_intent",
            category=intent,
            confidence=confidence,
            model_component="chatbot_model",
        ))


def record_product(category: str, confidence: float) -> None:
    with new_session() as session, session.begin():
        session.add(PredictionLog(
            prediction_type="product_classification",
            category=category,
            confidence=confidence,
            model_component="product_classifier",
        ))
