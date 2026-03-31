"""
NLP Pipeline for Aviation Intelligence.
- Entity extraction (airlines, airports, regulators)
- Sentiment analysis
- Topic classification
- Policy impact detection
"""
import re
from dataclasses import dataclass, field
from typing import Optional


@dataclass
class NLPResult:
    entities: dict = field(default_factory=dict)
    sentiment: float = 0.0
    sentiment_label: str = "neutral"
    topics: list[str] = field(default_factory=list)
    topic_scores: dict = field(default_factory=dict)
    impact_score: float = 0.0
    keywords: list[str] = field(default_factory=list)
    summary: str = ""


class AviationNLPPipeline:
    """
    NLP pipeline for aviation text analysis.
    Uses spaCy for NER, transformers for sentiment/classification.
    Falls back to rule-based methods when models are not available.
    """

    # Known aviation entity patterns
    AIRLINE_PATTERNS = {
        r"\bAir India\b": "Air India",
        r"\bIndiGo\b": "IndiGo",
        r"\bAmerican Airlines\b": "American Airlines",
        r"\bDelta\b(?:\s+Air\s+Lines)?": "Delta Air Lines",
        r"\bUnited Airlines\b": "United Airlines",
        r"\bSouthwest Airlines\b": "Southwest Airlines",
        r"\bBritish Airways\b": "British Airways",
        r"\bLufthansa\b": "Lufthansa",
        r"\bEmirates\b": "Emirates",
        r"\bQatar Airways\b": "Qatar Airways",
        r"\bSingapore Airlines\b": "Singapore Airlines",
        r"\bRyanair\b": "Ryanair",
        r"\bBoeing\b": "Boeing",
        r"\bAirbus\b": "Airbus",
    }

    REGULATOR_PATTERNS = {
        r"\bFAA\b": "FAA",
        r"\bDGCA\b": "DGCA",
        r"\bEASA\b": "EASA",
        r"\bCAA\b": "CAA",
        r"\bCAAC\b": "CAAC",
        r"\bICAO\b": "ICAO",
        r"\bIATA\b": "IATA",
        r"\bEurocontrol\b": "Eurocontrol",
    }

    TOPIC_KEYWORDS = {
        "safety": ["safety", "accident", "incident", "crash", "emergency", "airworthiness"],
        "regulation": ["regulation", "policy", "mandate", "directive", "compliance", "circular"],
        "finance": ["revenue", "profit", "loss", "earnings", "stock", "market", "bankruptcy"],
        "operations": ["delay", "cancellation", "route", "frequency", "capacity", "schedule"],
        "technology": ["technology", "digital", "innovation", "AI", "automation", "sustainable"],
        "labor": ["strike", "pilot", "crew", "union", "workforce", "hiring"],
        "environment": ["emission", "carbon", "sustainability", "SAF", "green", "climate"],
        "security": ["security", "threat", "cybersecurity", "terrorism", "screening"],
    }

    SENTIMENT_POSITIVE = [
        "growth", "profit", "expansion", "record", "increase", "improved",
        "partnership", "launch", "award", "milestone", "recovery", "strong",
    ]
    SENTIMENT_NEGATIVE = [
        "loss", "decline", "crash", "bankruptcy", "delay", "cancel",
        "grounding", "fine", "violation", "disruption", "shortage", "crisis",
    ]

    def __init__(self):
        self._spacy_model = None
        self._sentiment_model = None

    def _load_spacy(self):
        if self._spacy_model is None:
            try:
                import spacy
                self._spacy_model = spacy.load("en_core_web_sm")
            except (ImportError, OSError):
                self._spacy_model = None

    def analyze(self, text: str) -> NLPResult:
        """Run full NLP pipeline on text."""
        result = NLPResult()

        # 1. Entity extraction
        result.entities = self._extract_entities(text)

        # 2. Sentiment analysis
        result.sentiment, result.sentiment_label = self._analyze_sentiment(text)

        # 3. Topic classification
        result.topics, result.topic_scores = self._classify_topics(text)

        # 4. Impact score
        result.impact_score = self._compute_impact_score(text, result)

        # 5. Keyword extraction
        result.keywords = self._extract_keywords(text)

        # 6. Summary (first 2 sentences)
        sentences = re.split(r'[.!?]+', text)
        result.summary = ". ".join(s.strip() for s in sentences[:2] if s.strip()) + "."

        return result

    def _extract_entities(self, text: str) -> dict:
        entities = {"airlines": [], "regulators": [], "airports": [], "organizations": []}

        for pattern, name in self.AIRLINE_PATTERNS.items():
            if re.search(pattern, text, re.IGNORECASE):
                entities["airlines"].append(name)

        for pattern, name in self.REGULATOR_PATTERNS.items():
            if re.search(pattern, text, re.IGNORECASE):
                entities["regulators"].append(name)

        # IATA airport codes (3 uppercase letters in context)
        airport_codes = re.findall(r'\b([A-Z]{3})\b', text)
        # Filter common English words that are 3 uppercase letters
        stopwords = {"THE", "AND", "FOR", "WAS", "ARE", "BUT", "NOT", "YOU", "ALL", "CAN", "HER", "HIS"}
        entities["airports"] = [c for c in set(airport_codes) if c not in stopwords]

        # spaCy NER if available
        self._load_spacy()
        if self._spacy_model:
            doc = self._spacy_model(text[:5000])  # Limit text length
            for ent in doc.ents:
                if ent.label_ == "ORG" and ent.text not in entities["organizations"]:
                    entities["organizations"].append(ent.text)

        return entities

    def _analyze_sentiment(self, text: str) -> tuple[float, str]:
        """Rule-based sentiment scoring. Returns (score, label)."""
        text_lower = text.lower()
        pos_count = sum(1 for word in self.SENTIMENT_POSITIVE if word in text_lower)
        neg_count = sum(1 for word in self.SENTIMENT_NEGATIVE if word in text_lower)

        total = pos_count + neg_count
        if total == 0:
            return 0.0, "neutral"

        score = (pos_count - neg_count) / total
        if score > 0.2:
            label = "positive"
        elif score < -0.2:
            label = "negative"
        else:
            label = "neutral"

        return round(score, 3), label

    def _classify_topics(self, text: str) -> tuple[list[str], dict]:
        """Classify text into aviation topics."""
        text_lower = text.lower()
        scores = {}

        for topic, keywords in self.TOPIC_KEYWORDS.items():
            count = sum(1 for kw in keywords if kw.lower() in text_lower)
            if count > 0:
                scores[topic] = count

        if not scores:
            return ["general"], {"general": 1}

        sorted_topics = sorted(scores.keys(), key=lambda t: scores[t], reverse=True)
        return sorted_topics[:3], {t: scores[t] for t in sorted_topics[:3]}

    def _compute_impact_score(self, text: str, result: NLPResult) -> float:
        """Compute policy/news impact score (0-1)."""
        score = 0.0
        text_lower = text.lower()

        # High-impact keywords
        high_impact = ["mandatory", "grounding", "ban", "emergency", "suspension", "recall"]
        mid_impact = ["amendment", "new regulation", "revised", "updated", "notice"]

        for word in high_impact:
            if word in text_lower:
                score += 0.3

        for word in mid_impact:
            if word in text_lower:
                score += 0.15

        # More entities = more impact
        entity_count = sum(len(v) for v in result.entities.values())
        score += min(entity_count * 0.05, 0.2)

        # Negative sentiment → higher impact
        if result.sentiment < -0.3:
            score += 0.15

        return min(round(score, 3), 1.0)

    def _extract_keywords(self, text: str, top_n: int = 10) -> list[str]:
        """Extract key terms from text."""
        self._load_spacy()
        if self._spacy_model:
            doc = self._spacy_model(text[:5000])
            # Extract noun chunks
            chunks = [chunk.text.lower().strip() for chunk in doc.noun_chunks]
            # Count and return most common
            from collections import Counter
            counts = Counter(chunks)
            return [word for word, _ in counts.most_common(top_n)]

        # Fallback: simple word frequency
        words = re.findall(r'\b[a-zA-Z]{4,}\b', text.lower())
        stopwords = {"that", "this", "with", "from", "have", "been", "were", "they", "their", "will", "would", "could", "should"}
        words = [w for w in words if w not in stopwords]
        from collections import Counter
        return [w for w, _ in Counter(words).most_common(top_n)]


# Batch processing
class BatchNLPProcessor:
    """Process multiple documents through the NLP pipeline."""

    def __init__(self):
        self.pipeline = AviationNLPPipeline()

    def process_batch(self, documents: list[dict]) -> list[dict]:
        """
        Process a batch of documents.
        Each document: {"id": ..., "text": ..., "source_url": ...}
        """
        results = []
        for doc in documents:
            nlp_result = self.pipeline.analyze(doc.get("text", ""))
            results.append({
                "id": doc.get("id"),
                "entities": nlp_result.entities,
                "sentiment_score": nlp_result.sentiment,
                "sentiment_label": nlp_result.sentiment_label,
                "topics": nlp_result.topics,
                "impact_score": nlp_result.impact_score,
                "keywords": nlp_result.keywords,
                "summary": nlp_result.summary,
            })
        return results


# Singleton
nlp_pipeline = AviationNLPPipeline()
batch_processor = BatchNLPProcessor()
