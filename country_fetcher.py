"""
Async country data fetcher with rate limiting.

This module provides the core fetching logic for retrieving country data
from the API with proper rate limiting and error handling.
"""

import asyncio
import logging
from dataclasses import dataclass, field

import aiohttp
from aiolimiter import AsyncLimiter

logger = logging.getLogger(__name__)


@dataclass
class CountryData:
    """Successfully fetched country data."""

    iso_code: str
    data: dict = field(default_factory=dict)


@dataclass
class CountryError:
    """Failed country fetch with error details."""

    iso_code: str
    error: str
    status_code: int | None = None


@dataclass
class FetchResults:
    """Container for fetch results split into successes and failures."""

    successful: list[CountryData] = field(default_factory=list)
    failed: list[CountryError] = field(default_factory=list)

    @property
    def total(self) -> int:
        return len(self.successful) + len(self.failed)

    def summary(self) -> str:
        return (
            f"Total: {self.total} | "
            f"✅ Successful: {len(self.successful)} | "
            f"❌ Failed: {len(self.failed)}"
        )


class CountryFetcher:
    """
    Async fetcher for country data with rate limiting.

    Args:
        base_url: API base URL
        api_token: Bearer token for authentication
        requests_per_second: Rate limit (default: 10)
        max_concurrent: Optional concurrent request limit
        timeout_seconds: Request timeout (default: 30)
    """

    def __init__(
        self,
        base_url: str,
        api_token: str,
        requests_per_second: float = 10,
        max_concurrent: int | None = None,
        timeout_seconds: float = 30,
    ):
        self.base_url = base_url.rstrip("/")
        self.headers = {"Authorization": f"Bearer {api_token}"} if api_token else {}
        self.timeout = aiohttp.ClientTimeout(total=timeout_seconds)
        self.rate_limiter = AsyncLimiter(requests_per_second, 1)
        self.semaphore = asyncio.Semaphore(max_concurrent) if max_concurrent else None

    async def _fetch_one(
        self, session: aiohttp.ClientSession, iso_code: str
    ) -> CountryData | CountryError:
        """Fetch a single country with rate limiting."""

        async def do_fetch() -> CountryData | CountryError:
            async with self.rate_limiter:
                url = f"{self.base_url}/countries/{iso_code}"
                logger.debug(f"Fetching {iso_code}...")

                async with session.get(url) as response:
                    if response.status == 200:
                        data = await response.json()
                        return CountryData(iso_code=iso_code, data=data)
                    elif response.status == 404:
                        return CountryError(
                            iso_code=iso_code,
                            error="Country not found",
                            status_code=404,
                        )
                    else:
                        text = await response.text()
                        return CountryError(
                            iso_code=iso_code,
                            error=f"HTTP {response.status}: {text[:100]}",
                            status_code=response.status,
                        )

        try:
            if self.semaphore:
                async with self.semaphore:
                    return await do_fetch()
            return await do_fetch()

        except TimeoutError:
            return CountryError(iso_code=iso_code, error="Request timeout")
        except aiohttp.ClientError as e:
            return CountryError(iso_code=iso_code, error=f"Client error: {e}")
        except Exception as e:
            return CountryError(iso_code=iso_code, error=f"Unexpected error: {e}")

    async def fetch_all(self, iso_codes: list[str]) -> FetchResults:
        """
        Fetch all countries concurrently with rate limiting.

        Args:
            iso_codes: List of ISO country codes to fetch

        Returns:
            FetchResults containing successful and failed fetches
        """
        if not iso_codes:
            logger.warning("No ISO codes provided")
            return FetchResults()

        # Filter out empty strings
        iso_codes = [code.strip() for code in iso_codes if code.strip()]

        logger.info(f"Starting fetch for {len(iso_codes)} countries...")

        async with aiohttp.ClientSession(headers=self.headers, timeout=self.timeout) as session:
            tasks = [self._fetch_one(session, code) for code in iso_codes]
            raw_results = await asyncio.gather(*tasks)

        # Split results into successful and failed
        results = FetchResults()
        for result in raw_results:
            if isinstance(result, CountryData):
                results.successful.append(result)
            else:
                results.failed.append(result)

        logger.info(results.summary())
        return results

    def run(self, iso_codes: list[str]) -> FetchResults:
        """Synchronous wrapper for fetch_all."""
        return asyncio.run(self.fetch_all(iso_codes))
