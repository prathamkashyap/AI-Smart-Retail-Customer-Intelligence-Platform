from __future__ import annotations

from datetime import UTC, datetime
from typing import Literal

from pydantic import BaseModel, Field, field_validator, model_serializer


def _serialize_utc(value):
    if isinstance(value, datetime):
        return (value.replace(tzinfo=UTC) if value.tzinfo is None else value.astimezone(UTC)).isoformat().replace("+00:00", "Z")
    if isinstance(value, dict):
        return {key: _serialize_utc(item) for key, item in value.items()}
    if isinstance(value, list):
        return [_serialize_utc(item) for item in value]
    return value


class ApiModel(BaseModel):
    model_config = {"extra": "forbid"}

    @model_serializer(mode="wrap")
    def serialize_utc_datetimes(self, handler):
        return _serialize_utc(handler(self))


class PreprocessingMeta(ApiModel):
    original_size: list[int]
    resized_size: list[int]
    has_blur: bool
    edge_pixels: int


class ProductClassificationResponse(ApiModel):
    category: str | None
    confidence: float | None = Field(default=None, ge=0, le=1)
    all_probabilities: dict[str, float]
    preprocessing: PreprocessingMeta
    rejected: bool
    rejection_threshold: float = Field(ge=0, le=1)
    model_version: str


class VisualSearchMatch(ApiModel):
    item_id: str
    title: str
    category: str | None = None
    image_id: str | None = None
    similarity: float = Field(ge=-1, le=1)


class VisualSearchResponse(ApiModel):
    model_version: str
    no_match: bool
    minimum_similarity: float = Field(ge=-1, le=1)
    results: list[VisualSearchMatch]
    preprocessing: PreprocessingMeta


class SentimentRequest(ApiModel):
    text: str = Field(min_length=1, max_length=4000)

    @field_validator("text")
    @classmethod
    def non_blank(cls, value: str) -> str:
        if not value.strip():
            raise ValueError("text must contain non-whitespace characters")
        return value


class AspectMention(ApiModel):
    aspect: str
    terms: list[str]
    aspect_sentiment: Literal["Positive", "Negative", "Neutral"] | None = None


class SentimentResponse(ApiModel):
    text: str
    sentiment: Literal["Positive", "Negative", "Neutral"]
    confidence: float = Field(ge=0, le=1)
    clean_tokens: list[str]
    aspects: list[AspectMention] = []


class ChatbotRequest(ApiModel):
    message: str = Field(min_length=1, max_length=2000)
    previous_intent: str | None = Field(default=None, max_length=64)

    @field_validator("message")
    @classmethod
    def non_blank(cls, value: str) -> str:
        if not value.strip():
            raise ValueError("message must contain non-whitespace characters")
        return value


class KnowledgeCitation(ApiModel):
    kb_id: str
    title: str


class ChatbotResponse(ApiModel):
    user_message: str
    bot_response: str
    intent: str
    confidence: float = Field(ge=0, le=1)
    citations: list[KnowledgeCitation] = []
    abstained: bool = False


class CustomerCreateRequest(ApiModel):
    customer_code: str = Field(min_length=3, max_length=50, pattern=r"^[A-Za-z0-9][A-Za-z0-9_-]*$")
    name: str = Field(min_length=1, max_length=100)


class CustomerResponse(ApiModel):
    customer_code: str
    name: str
    created_at: datetime


class CheckInRequest(ApiModel):
    occurred_at: datetime | None = None


class CheckInResponse(ApiModel):
    id: int
    customer_code: str
    occurred_at: datetime
    idempotent_replay: bool


class DailyVisitStat(ApiModel):
    date: str
    visits: int
    unique_customers: int
    returning_customers: int


class MonthlyVisitStat(ApiModel):
    month: str
    visits: int
    unique_customers: int


class SentimentDistribution(ApiModel):
    positive: int
    negative: int
    neutral: int


class PeriodChange(ApiModel):
    current: int
    previous: int
    percent: float | None


class DashboardStatsResponse(ApiModel):
    range_start: datetime
    range_end: datetime
    total_visits: int
    unique_customers: int
    returning_customers: int
    unknown_customers: int
    period_change: PeriodChange
    positive_reviews: int
    negative_reviews: int
    neutral_reviews: int
    sentiment_distribution: SentimentDistribution
    daily_visits: list[DailyVisitStat]
    monthly_visits: list[MonthlyVisitStat]
    top_product_categories: dict[str, int]


class PageMeta(ApiModel):
    limit: int
    offset: int
    total: int


class VisitItem(ApiModel):
    id: int
    customer_code: str
    status: str
    confidence: float
    visit_time: datetime


class VisitsPage(ApiModel):
    items: list[VisitItem]
    page: PageMeta


class PredictionLogItem(ApiModel):
    id: int
    prediction_type: str
    category: str | None
    confidence: float
    model_component: str | None
    created_at: datetime


class PredictionLogsPage(ApiModel):
    items: list[PredictionLogItem]
    page: PageMeta


class ReviewItem(ApiModel):
    id: int
    text: str
    sentiment: Literal["Positive", "Negative", "Neutral"]
    confidence: float
    created_at: datetime


class ReviewsPage(ApiModel):
    reviews: list[ReviewItem]
    page: PageMeta


class HealthResponse(ApiModel):
    status: Literal["Healthy", "Degraded"]
    version: str
    models_loaded: bool
    components: dict[str, bool]
    schema_revision: str | None
    artifacts: dict[str, dict[str, str | bool]]
    environment: str


class ReadinessResponse(ApiModel):
    ready: bool
    schema_revision: str | None
    components: dict[str, bool]
