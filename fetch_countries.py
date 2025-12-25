"""
Production-ready rate-limited API fetcher
"""

import asyncio
import logging
from dataclasses import dataclass

import aiohttp
from aiolimiter import AsyncLimiter

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


@dataclass
class FetchResult:
    country: str
    data: dict | None = None
    error: str | None = None
    status_code: int | None = None


class CountryFetcher:
    def __init__(
        self,
        base_url: str,
        api_token: str,
        requests_per_second: float = 10,
        timeout_seconds: float = 30,
    ):
        self.base_url = base_url
        self.headers = {"Authorization": f"Bearer {api_token}"}
        self.timeout = aiohttp.ClientTimeout(total=timeout_seconds)
        self.rate_limiter = AsyncLimiter(requests_per_second, 1)

    async def _fetch_one(
        self, session: aiohttp.ClientSession, country: str
    ) -> FetchResult:
        async def do_fetch():
            async with self.rate_limiter:
                url = f"{self.base_url}/countries/{country}"
                async with session.get(url) as response:
                    if response.status == 200:
                        data = await response.json()
                        return FetchResult(country=country, data=data, status_code=200)
                    elif response.status == 404:
                        return FetchResult(country=country, status_code=404)
                    else:
                        return FetchResult(
                            country=country,
                            error=f"HTTP {response.status}",
                            status_code=response.status,
                        )

        try:
            return await do_fetch()

        except TimeoutError:
            return FetchResult(country=country, error="Timeout")
        except aiohttp.ClientError as e:
            return FetchResult(country=country, error=str(e))

    async def fetch_all(self, countries: list[str]) -> list[FetchResult]:
        logger.info(f"Fetching {len(countries)} countries...")

        async with aiohttp.ClientSession(
            headers=self.headers, timeout=self.timeout
        ) as session:
            tasks = [self._fetch_one(session, c) for c in countries]
            results = await asyncio.gather(*tasks)

        # Log summary
        successful = sum(1 for r in results if r.data)
        not_found = sum(1 for r in results if r.status_code == 404)
        errors = sum(1 for r in results if r.error)

        logger.info(f"Successful: {successful}")
        logger.info(f"Not found: {not_found}")
        logger.info(f"Errors: {errors}")

        return results

    def run(self, countries: list[str]) -> list[FetchResult]:
        """Sync wrapper"""
        return asyncio.run(self.fetch_all(countries))
