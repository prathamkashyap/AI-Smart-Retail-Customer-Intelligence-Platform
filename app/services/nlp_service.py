import re
import logging
from typing import List, Dict, Any, Tuple, Optional
import nltk
from nltk.corpus import stopwords, wordnet
from nltk.stem import WordNetLemmatizer
from nltk.tokenize import word_tokenize

from app.config import settings
from app.nltk_data import configure_nltk_data

logger = logging.getLogger("nlp_service")

# Provision three verified vendored archives in a private local cache. The
# repository checkout is intentionally not trusted as an NLTK runtime path.
configure_nltk_data()

# Negation cues must survive stopword removal: dropping them makes
# "not good" and "good" identical feature vectors (M3 audit finding).
NEGATION_TOKENS = {
    "not", "no", "nor", "never", "cannot", "without",
    "hardly", "barely", "scarcely", "aint",
}

# Irregular negated contractions normalized before punctuation stripping.
_CONTRACTION_MAP = {
    "can't": "cannot",
    "won't": "will not",
    "shan't": "shall not",
    "ain't": "is not",
}

# Curated retail aspect lexicon (M3). Aspect-level *polarity* has no licensed
# labels, so detection reports mentions only; sentiment is attached solely
# when exactly one aspect is present (see analyze_aspects).
ASPECT_LEXICON: Dict[str, List[str]] = {
    "quality": ["quality", "well made", "well-made", "craftsmanship", "material",
                "cheap", "flimsy", "sturdy", "poorly made", "defective"],
    "comfort": ["comfortable", "comfy", "cozy", "uncomfortable", "stiff", "soft",
                "rough", "breathable", "scratchy", "cushioned"],
    "price": ["price", "cost", "expensive", "cheap", "affordable", "overpriced",
              "value", "worth", "bargain", "pricey", "discount"],
    "design": ["design", "style", "look", "aesthetic", "color", "colour",
               "pattern", "cute", "sleek", "ugly", "beautiful"],
    "delivery": ["delivery", "shipping", "shipped", "arrived", "late", "package",
                 "courier", "dispatch", "delivered", "shipment"],
    "support": ["support", "service", "staff", "customer service", "representative",
                "rude", "unhelpful", "responsive", "warranty", "complaint",
                "assistant", "agent"],
    "packaging": ["packaging", "packaged", "box", "wrapped", "packaging damaged"],
    "sizing": ["size", "fit", "sizing", "too small", "too big", "runs small",
               "runs large", "tight", "loose"],
    "durability": ["durable", "durability", "lasted", "broke", "broken", "wear",
                   "tear", "long lasting", "long-lasting", "fell apart"],
}


class NLPService:

    def __init__(self):
        try:
            self.stop_words = set(stopwords.words("english")) - NEGATION_TOKENS
        except LookupError:
            self.stop_words = {
                "the", "a", "an", "is", "are", "was", "were", "and", "or", "but", "in", "on", "at", "to", "for"
            } - NEGATION_TOKENS
        try:
            wordnet.ensure_loaded()
        except LookupError:
            logger.warning("WordNet is unavailable from a trusted NLTK data directory. Using tokens without lemmatization.")
            self.lemmatizer = None
        else:
            self.lemmatizer = WordNetLemmatizer()

    def preprocess_text(self, text: str) -> Dict[str, Any]:
        """
        Full text preprocessing pipeline:
        - Lowercasing
        - URL and HTML cleaning
        - Punctuation & number removal
        - Tokenization
        - Stopwords removal
        - Lemmatization
        """
        if not text or not isinstance(text, str):
            return {"clean_text": "", "tokens": []}

        # 1. Lowercase
        cleaned = text.lower()

        # 1b. Normalize negated contractions before punctuation removal so
        # "n't" survives as the token "not" (M3 negation fix).
        for contraction, expansion in _CONTRACTION_MAP.items():
            cleaned = cleaned.replace(contraction, expansion)
        cleaned = re.sub(r"n['’]t\b", " not", cleaned)

        # 2. Clean URLs, HTML tags, special chars
        cleaned = re.sub(r"https?://\S+|www\.\S+", "", cleaned)
        cleaned = re.sub(r"<.*?>", "", cleaned)
        cleaned = re.sub(r"[^\w\s]", "", cleaned)
        cleaned = re.sub(r"\d+", "", cleaned)

        # 3. Tokenize
        try:
            raw_tokens = word_tokenize(cleaned)
        except Exception:
            raw_tokens = cleaned.split()

        # 4. Remove Stopwords & Lemmatize
        tokens = []
        for tok in raw_tokens:
            tok = tok.strip()
            if tok and tok not in self.stop_words and len(tok) > 1:
                lemmatized = self.lemmatizer.lemmatize(tok) if self.lemmatizer else tok
                tokens.append(lemmatized)

        clean_str = " ".join(tokens)
        return {
            "original_text": text,
            "clean_text": clean_str,
            "tokens": tokens,
        }

    def analyze_sentiment(
        self, text: str, model: Optional[Any] = None, vectorizer: Optional[Any] = None
    ) -> Dict[str, Any]:
        """
        Predicts sentiment (Positive, Negative, Neutral) and confidence score.
        """
        prep = self.preprocess_text(text)
        clean_text = prep["clean_text"]

        if model is not None and vectorizer is not None:
            try:
                vec = vectorizer.transform([clean_text if clean_text else text.lower()])
                probs = model.predict_proba(vec)[0]
                classes = model.classes_

                best_idx = int(probs.argmax())
                sentiment = str(classes[best_idx])
                # Artifacts trained on numeric labels (legacy 0/1/2 encoding)
                # are mapped back to the public label names.
                if sentiment not in ("Positive", "Negative", "Neutral"):
                    sentiment = {"0": "Negative", "1": "Neutral", "2": "Positive"}.get(sentiment, sentiment)
                confidence = float(probs[best_idx])
            except Exception as e:
                logger.error(f"Error in ML sentiment prediction: {e}")
                sentiment, confidence = self._rule_based_sentiment(text, prep["tokens"])
        else:
            sentiment, confidence = self._rule_based_sentiment(text, prep["tokens"])

        return {
            "text": text,
            "sentiment": sentiment,
            "confidence": round(confidence, 4),
            "clean_tokens": prep["tokens"],
            "aspects": self.detect_aspects(text, sentiment, confidence),
        }

    def detect_aspects(self, text: str, sentiment: Optional[str] = None,
                       confidence: Optional[float] = None) -> List[Dict[str, Any]]:
        """Curated aspect-mention detection (lexicon, no trained polarity).

        Returns one entry per detected aspect with the matched term. A
        per-aspect sentiment is attached ONLY when exactly one distinct aspect
        is present and an overall sentiment was supplied; otherwise
        ``aspect_sentiment`` is null (explicit abstention — no aspect labels
        exist for retail polarity).
        """
        lowered = " " + re.sub(r"\s+", " ", (text or "").lower()) + " "
        found: Dict[str, List[str]] = {}
        for aspect, terms in ASPECT_LEXICON.items():
            hits = []
            for term in terms:
                needle = " " + term + " "
                if needle in lowered or (" " + term) in lowered:
                    hits.append(term)
            if hits:
                found[aspect] = hits
        single = len(found) == 1
        out = []
        for aspect, hits in found.items():
            out.append({
                "aspect": aspect,
                "terms": hits,
                "aspect_sentiment": sentiment if (single and sentiment) else None,
            })
        return out

    def _rule_based_sentiment(self, text: str, tokens: List[str]) -> Tuple[str, float]:
        """Rule-based lexicon fallback for sentiment classification."""
        pos_words = {
            "good", "great", "excellent", "love", "awesome", "fantastic", "amazing",
            "superb", "best", "like", "happy", "satisfied", "quality", "fast", "friendly",
            "perfect", "recommend", "wonderful", "top"
        }
        neg_words = {
            "bad", "terrible", "horrible", "worst", "poor", "hate", "disappointed",
            "slow", "broken", "defective", "useless", "return", "refund", "damaged",
            "rude", "waste", "unhappy", "problem", "late"
        }

        pos_count = sum(1 for t in tokens if t in pos_words)
        neg_count = sum(1 for t in tokens if t in neg_words)

        if pos_count > neg_count:
            return "Positive", min(0.95, 0.65 + 0.1 * (pos_count - neg_count))
        elif neg_count > pos_count:
            return "Negative", min(0.95, 0.65 + 0.1 * (neg_count - pos_count))
        else:
            return "Neutral", 0.75


nlp_service = NLPService()
