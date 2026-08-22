"""
Collector for CourtListener (https://www.courtlistener.com), a free public
API for federal (and many state) court opinions -- the initial dataset
source for this platform. Structured as a standalone async client so it
can be unit-tested against recorded fixtures (see tests/test_ingestion.py)
without hitting the live API.
"""
from dataclasses import dataclass
from datetime import date

import httpx
from tenacity import retry, stop_after_attempt, wait_exponential

from app.core.config import settings


@dataclass
class RawOpinion:
    external_id: str
    case_name: str
    court: str
    docket_number: str | None
    filed_date: str | None
    citation: str | None
    absolute_url: str
    plain_text: str | None
    download_url: str | None  # PDF, if plain_text isn't available


class CourtListenerClient:
    def __init__(self, api_token: str | None = None, base_url: str | None = None):
        self.base_url = (base_url or settings.courtlistener_api_base).rstrip("/")
        token = api_token or settings.courtlistener_api_token
        headers = {"Authorization": f"Token {token}"} if token else {}
        self._client = httpx.AsyncClient(base_url=self.base_url, headers=headers, timeout=30.0)

    async def aclose(self):
        await self._client.aclose()

    @retry(stop=stop_after_attempt(4), wait=wait_exponential(multiplier=1, min=2, max=30))
    async def _get(self, path: str, params: dict) -> dict:
        resp = await self._client.get(path, params=params)
        resp.raise_for_status()
        return resp.json()

    async def search_opinions(
        self,
        court: str | None = None,
        filed_after: date | None = None,
        filed_before: date | None = None,
        query: str | None = None,
        max_results: int = 100,
    ) -> list[RawOpinion]:
        """Page through /search/ results, mapping each hit to a RawOpinion.

        This intentionally does the minimum necessary to identify and fetch
        each opinion -- full text is fetched separately via `get_opinion_text`
        so that search (cheap, paginated) and text retrieval (expensive) can
        be rate-limited and retried independently.
        """
        params = {"type": "o", "order_by": "score desc"}
        if court:
            params["court"] = court
        if query:
            params["q"] = query
        if filed_after:
            params["filed_after"] = filed_after.isoformat()
        if filed_before:
            params["filed_before"] = filed_before.isoformat()

        results: list[RawOpinion] = []
        path = "/search/"
        while path and len(results) < max_results:
            data = await self._get(path, params if path == "/search/" else {})
            for hit in data.get("results", []):
                results.append(
                    RawOpinion(
                        external_id=str(hit.get("id")),
                        case_name=hit.get("caseName", "Untitled Opinion"),
                        court=hit.get("court", ""),
                        docket_number=hit.get("docketNumber"),
                        filed_date=hit.get("dateFiled"),
                        citation=", ".join(hit.get("citation", [])) if hit.get("citation") else None,
                        absolute_url=f"https://www.courtlistener.com{hit.get('absolute_url', '')}",
                        plain_text=None,  # fetched lazily
                        download_url=hit.get("download_url"),
                    )
                )
                if len(results) >= max_results:
                    break
            path = data.get("next")  # CourtListener returns a full next-page URL or None
            params = {}
        return results

    @retry(stop=stop_after_attempt(4), wait=wait_exponential(multiplier=1, min=2, max=30))
    async def get_opinion_text(self, external_id: str) -> str | None:
        """Fetch the full text of a single opinion, preferring CourtListener's
        pre-extracted plain_text field over re-parsing a PDF ourselves.
        """
        data = await self._get(f"/opinions/{external_id}/", {})
        return (
            data.get("plain_text")
            or data.get("html_with_citations")
            or data.get("html")
            or None
        )
