"""
Automated Data Tagging Engine.

Identifies regulator, country, region, entities, and categories
from raw text data (policies, news, documents).
"""
import re
from dataclasses import dataclass, field

# Regulator patterns mapped to codes, countries, regions
REGULATOR_MAP = {
    "FAA": {"country": "US", "region": "NAM", "name": "Federal Aviation Administration"},
    "DGCA": {"country": "IN", "region": "APAC", "name": "Directorate General of Civil Aviation"},
    "EASA": {"country": None, "region": "EUR", "name": "European Union Aviation Safety Agency"},
    "EUROCONTROL": {"country": None, "region": "EUR", "name": "Eurocontrol"},
    "CAA": {"country": "GB", "region": "EUR", "name": "Civil Aviation Authority"},
    "CAAC": {"country": "CN", "region": "APAC", "name": "Civil Aviation Administration of China"},
    "CAAS": {"country": "SG", "region": "APAC", "name": "Civil Aviation Authority of Singapore"},
    "GCAA": {"country": "AE", "region": "MEA", "name": "General Civil Aviation Authority"},
    "ICAO": {"country": None, "region": None, "name": "International Civil Aviation Organization"},
    "IATA": {"country": None, "region": None, "name": "International Air Transport Association"},
}

CATEGORY_KEYWORDS = {
    "safety": [
        "safety", "accident", "incident", "airworthiness", "emergency",
        "hazard", "crash", "fatality", "inspection", "audit", "compliance",
    ],
    "finance": [
        "revenue", "profit", "loss", "financial", "stock", "earnings",
        "dividend", "bankruptcy", "acquisition", "merger", "investment",
        "ipo", "market cap", "quarterly results",
    ],
    "operations": [
        "flight", "route", "schedule", "delay", "cancellation", "capacity",
        "load factor", "fleet", "aircraft", "operations", "traffic",
        "maintenance", "mro", "turnaround",
    ],
    "policy": [
        "regulation", "policy", "circular", "directive", "amendment",
        "mandate", "rule", "law", "legislation", "standards", "advisory",
        "bilateral", "open skies", "slot allocation",
    ],
}

AIRLINE_PATTERNS = [
    r"\b(Air India|IndiGo|SpiceJet|GoFirst|Vistara|Akasa Air)\b",
    r"\b(American Airlines|Delta Air Lines|United Airlines|Southwest Airlines|JetBlue)\b",
    r"\b(British Airways|Ryanair|easyJet|Lufthansa|Air France|KLM)\b",
    r"\b(Emirates|Qatar Airways|Etihad|Turkish Airlines|Saudia)\b",
    r"\b(Singapore Airlines|Cathay Pacific|ANA|JAL|Korean Air|Qantas)\b",
    r"\b(China Southern|Air China|China Eastern|Hainan Airlines)\b",
    r"\b(LATAM|Avianca|Copa Airlines|Gol|Azul)\b",
    r"\b(Ethiopian Airlines|Kenya Airways|South African Airways)\b",
]

SUPPLIER_PATTERNS = [
    r"\b(Boeing|Airbus|Embraer|Bombardier|ATR|Comac)\b",
    r"\b(Honeywell|3M|GE Aviation|Rolls[-\s]Royce|Pratt\s*&\s*Whitney|CFM|Safran)\b",
    r"\b(Raytheon|Collins Aerospace|L3Harris|BAE Systems|Thales)\b",
    r"\b(Lufthansa Technik|ST Engineering|SIA Engineering|HAECO|AAR Corp)\b",
]

AIRPORT_PATTERN = r"\b([A-Z]{3})\b"  # IATA codes


@dataclass
class TagResult:
    regulators: list[str] = field(default_factory=list)
    countries: list[str] = field(default_factory=list)
    regions: list[str] = field(default_factory=list)
    categories: list[str] = field(default_factory=list)
    airlines: list[str] = field(default_factory=list)
    airports: list[str] = field(default_factory=list)
    suppliers: list[str] = field(default_factory=list)
    segment: str | None = None
    market_type: str | None = None


class TaggingEngine:
    """Automated tagging engine for aviation data."""

    def tag(self, text: str, source_url: str = "") -> TagResult:
        result = TagResult()
        text_lower = text.lower()

        # 1. Identify regulators
        for code, info in REGULATOR_MAP.items():
            if code.lower() in text_lower or info["name"].lower() in text_lower:
                result.regulators.append(code)
                if info["country"]:
                    result.countries.append(info["country"])
                if info["region"]:
                    result.regions.append(info["region"])

        # Also check URL for regulator identification
        if source_url:
            url_lower = source_url.lower()
            for code, info in REGULATOR_MAP.items():
                if code.lower() in url_lower:
                    if code not in result.regulators:
                        result.regulators.append(code)

        # 2. Categorize content
        category_scores: dict[str, int] = {}
        for category, keywords in CATEGORY_KEYWORDS.items():
            score = sum(1 for kw in keywords if kw in text_lower)
            if score > 0:
                category_scores[category] = score
        
        result.categories = sorted(category_scores, key=category_scores.get, reverse=True)

        # 3. Extract airline entities
        for pattern in AIRLINE_PATTERNS:
            matches = re.findall(pattern, text, re.IGNORECASE)
            result.airlines.extend(matches)
        result.airlines = list(set(result.airlines))

        # 4. Extract supplier entities
        for pattern in SUPPLIER_PATTERNS:
            matches = re.findall(pattern, text, re.IGNORECASE)
            result.suppliers.extend(matches)
        result.suppliers = list(set(result.suppliers))

        # 5. Determine segment
        if any(w in text_lower for w in ["cargo", "freight", "logistics"]):
            result.segment = "cargo"
        elif any(w in text_lower for w in ["mro", "maintenance", "repair", "overhaul"]):
            result.segment = "mro"
        elif any(w in text_lower for w in ["military", "defense", "combat"]):
            result.segment = "military"
        else:
            result.segment = "passenger"

        # 6. Determine market type
        if any(w in text_lower for w in ["secondary market", "aftermarket", "used", "surplus"]):
            result.market_type = "secondary"
        elif any(w in text_lower for w in ["emerging market", "startup", "new entrant"]):
            result.market_type = "emerging"
        else:
            result.market_type = "primary"

        # Deduplicate
        result.countries = list(set(result.countries))
        result.regions = list(set(result.regions))

        return result


# Singleton
tagging_engine = TaggingEngine()
