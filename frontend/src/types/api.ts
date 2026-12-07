export type TabId =
  | 'dashboard'
  | 'retail'
  | 'face'
  | 'product'
  | 'sentiment'
  | 'chatbot'
  | 'stats';

export interface HealthResponse {
  status: string;
  version?: string;
  models_loaded?: boolean;
  environment?: string;
  schema_revision?: string | null;
  components: Record<string, boolean>;
}

export interface DailyVisitPoint {
  date: string;
  visits: number;
  returning: number;
}

export interface SentimentDistribution {
  positive: number;
  neutral: number;
  negative: number;
}

export interface DashboardStatsResponse {
  total_visits: number;
  returning_customers: number;
  unknown_customers: number;
  positive_reviews: number;
  neutral_reviews: number;
  negative_reviews: number;
  daily_visits: DailyVisitPoint[];
  sentiment_distribution: SentimentDistribution;
  top_product_categories: Record<string, number>;
}

export interface PredictionLogItem {
  id: number;
  prediction_type: string;
  category: string;
  confidence: number;
  created_at: string;
}

export interface LogsResponse {
  items: PredictionLogItem[];
  page: {
    limit: number;
    offset: number;
    total: number;
  };
}

export interface PreprocessingMeta {
  original_size: number[];
  resized_size: number[];
  has_blur?: boolean;
  edge_pixels?: number;
}

export interface ProductClassifyResponse {
  category: string;
  confidence: number;
  all_probabilities: Record<string, number>;
  preprocessing?: PreprocessingMeta;
  rejected: boolean;
  rejection_threshold: number;
  model_version?: string;
}

export interface VisualSearchItem {
  item_id: string;
  title: string;
  category?: string;
  image_id?: string;
  similarity: number;
}

export interface VisualSearchResponse {
  model_version?: string;
  no_match: boolean;
  minimum_similarity: number;
  preprocessing?: PreprocessingMeta;
  results: VisualSearchItem[];
}

export interface AspectMention {
  aspect: string;
  aspect_sentiment: string | null;
}

export interface SentimentResponse {
  text: string;
  sentiment: 'Positive' | 'Negative' | 'Neutral' | string;
  confidence: number;
  clean_tokens: string[];
  aspects?: AspectMention[];
}

export interface ChatCitation {
  kb_id: string;
  title?: string;
}

export interface ChatbotResponse {
  bot_response: string;
  intent?: string;
  confidence: number;
  citations?: ChatCitation[];
  abstained?: boolean;
}

export interface RetailSummaryResponse {
  dataset: string;
  total_lines: number;
  doc_type_counts: Record<string, number>;
  min_invoice_ts: string | null;
  max_invoice_ts: string | null;
  null_customer_id_lines: number;
  null_customer_id_share: number | null;
  total_line_amount_gbp: number;
  note: string;
}

export interface PeriodRevenue {
  period: string;
  gross_revenue_gbp: number;
  net_revenue_gbp: number;
  lines: number;
}

export interface RevenueTrendResponse {
  granularity: string;
  currency: string;
  timezone: string;
  dataset: string;
  periods: PeriodRevenue[];
}

export interface ApiErrorShape {
  code?: string;
  message?: string;
  request_id?: string;
}
