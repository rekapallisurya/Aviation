"""
API clients for external aviation data sources.
- OpenSky Network
- FlightAware AeroAPI
- Yahoo Finance
"""
import httpx
from datetime import datetime, timedelta
from typing import Optional
from backend.common.config import get_settings

settings = get_settings()


class OpenSkyClient:
    """Client for OpenSky Network REST API — free real-time flight tracking."""
    
    BASE_URL = "https://opensky-network.org/api"

    def __init__(self):
        auth = None
        if settings.opensky_username and settings.opensky_password:
            auth = (settings.opensky_username, settings.opensky_password)
        self._auth = auth

    async def get_all_states(self, bbox: Optional[tuple] = None) -> dict:
        """Get all current aircraft states."""
        params = {}
        if bbox:
            params.update({
                "lamin": bbox[0], "lomin": bbox[1],
                "lamax": bbox[2], "lomax": bbox[3],
            })
        
        async with httpx.AsyncClient(timeout=30) as client:
            resp = await client.get(
                f"{self.BASE_URL}/states/all",
                params=params,
                auth=self._auth,
            )
            resp.raise_for_status()
            return resp.json()

    async def get_flights_by_aircraft(self, icao24: str, begin: int, end: int) -> list:
        """Get flights for a specific aircraft."""
        async with httpx.AsyncClient(timeout=30) as client:
            resp = await client.get(
                f"{self.BASE_URL}/flights/aircraft",
                params={"icao24": icao24, "begin": begin, "end": end},
                auth=self._auth,
            )
            resp.raise_for_status()
            return resp.json()

    async def get_arrivals(self, airport_icao: str, begin: int, end: int) -> list:
        """Get arrivals for an airport."""
        async with httpx.AsyncClient(timeout=30) as client:
            resp = await client.get(
                f"{self.BASE_URL}/flights/arrival",
                params={"airport": airport_icao, "begin": begin, "end": end},
                auth=self._auth,
            )
            resp.raise_for_status()
            return resp.json()

    async def get_departures(self, airport_icao: str, begin: int, end: int) -> list:
        """Get departures from an airport."""
        async with httpx.AsyncClient(timeout=30) as client:
            resp = await client.get(
                f"{self.BASE_URL}/flights/departure",
                params={"airport": airport_icao, "begin": begin, "end": end},
                auth=self._auth,
            )
            resp.raise_for_status()
            return resp.json()


class FlightAwareClient:
    """Client for FlightAware AeroAPI v4."""
    
    BASE_URL = "https://aeroapi.flightaware.com/aeroapi"

    def __init__(self):
        self._api_key = settings.flightaware_api_key

    async def _request(self, path: str, params: dict = None) -> dict:
        if not self._api_key:
            raise ValueError("FlightAware API key not configured")
        
        async with httpx.AsyncClient(timeout=30) as client:
            resp = await client.get(
                f"{self.BASE_URL}{path}",
                params=params,
                headers={"x-apikey": self._api_key},
            )
            resp.raise_for_status()
            return resp.json()

    async def get_flight(self, flight_id: str) -> dict:
        return await self._request(f"/flights/{flight_id}")

    async def get_airport_flights(self, airport_code: str, flight_type: str = "arrivals") -> dict:
        return await self._request(f"/airports/{airport_code}/flights/{flight_type}")

    async def get_airline_flights(self, airline_code: str) -> dict:
        return await self._request(f"/operators/{airline_code}/flights")

    async def search_flights(self, query: str) -> dict:
        return await self._request("/flights/search", params={"query": query})


class YahooFinanceClient:
    """Client for fetching stock/financial data from Yahoo Finance."""

    async def get_quote(self, ticker: str) -> dict:
        """Get real-time stock quote."""
        async with httpx.AsyncClient(timeout=15) as client:
            resp = await client.get(
                f"https://query1.finance.yahoo.com/v8/finance/chart/{ticker}",
                params={"interval": "1d", "range": "5d"},
                headers={"User-Agent": "AviationIntel/1.0"},
            )
            resp.raise_for_status()
            data = resp.json()
            chart = data.get("chart", {}).get("result", [{}])[0]
            meta = chart.get("meta", {})
            
            return {
                "ticker": ticker,
                "price": meta.get("regularMarketPrice"),
                "previous_close": meta.get("previousClose"),
                "market_cap": meta.get("marketCap"),
                "currency": meta.get("currency"),
                "exchange": meta.get("exchangeName"),
                "fetched_at": datetime.utcnow().isoformat(),
            }

    async def get_financials(self, ticker: str) -> dict:
        """Get income statement / balance sheet data."""
        async with httpx.AsyncClient(timeout=15) as client:
            resp = await client.get(
                f"https://query2.finance.yahoo.com/v10/finance/quoteSummary/{ticker}",
                params={"modules": "incomeStatementHistory,balanceSheetHistory"},
                headers={"User-Agent": "AviationIntel/1.0"},
            )
            resp.raise_for_status()
            return resp.json().get("quoteSummary", {}).get("result", [{}])[0]

    async def get_historical(self, ticker: str, period: str = "1y") -> list:
        """Get historical price data."""
        async with httpx.AsyncClient(timeout=15) as client:
            resp = await client.get(
                f"https://query1.finance.yahoo.com/v8/finance/chart/{ticker}",
                params={"interval": "1d", "range": period},
                headers={"User-Agent": "AviationIntel/1.0"},
            )
            resp.raise_for_status()
            data = resp.json()
            result = data.get("chart", {}).get("result", [{}])[0]
            timestamps = result.get("timestamp", [])
            quotes = result.get("indicators", {}).get("quote", [{}])[0]

            return [
                {
                    "date": datetime.fromtimestamp(ts).date().isoformat(),
                    "open": quotes.get("open", [None])[i],
                    "high": quotes.get("high", [None])[i],
                    "low": quotes.get("low", [None])[i],
                    "close": quotes.get("close", [None])[i],
                    "volume": quotes.get("volume", [None])[i],
                }
                for i, ts in enumerate(timestamps)
                if i < len(quotes.get("close", []))
            ]


# Singleton instances
opensky_client = OpenSkyClient()
flightaware_client = FlightAwareClient()
yahoo_finance_client = YahooFinanceClient()
