import httpx
import logging
from typing import Optional

logger = logging.getLogger(__name__)


class QwenpawClient:
    """HTTP client for qwenpaw AI service."""

    def __init__(
        self,
        base_url: str,
        timeout_seconds: int = 300,
        api_key: Optional[str] = None,
    ):
        self.base_url = base_url.rstrip("/")
        self.timeout_seconds = timeout_seconds
        self.api_key = api_key

    async def run(self, endpoint: str, payload: dict) -> dict:
        """Send a request to qwenpaw and return parsed JSON response."""
        headers = {"Content-Type": "application/json"}
        if self.api_key:
            headers["Authorization"] = f"Bearer {self.api_key}"

        url = f"{self.base_url}{endpoint}"
        logger.info(f"Calling qwenpaw: POST {url}")

        try:
            async with httpx.AsyncClient(timeout=self.timeout_seconds) as client:
                response = await client.post(url, json=payload, headers=headers)
                response.raise_for_status()
                result = response.json()
                logger.info(f"qwenpaw response received successfully")
                return result
        except httpx.TimeoutException:
            logger.error(f"qwenpaw request timed out after {self.timeout_seconds}s")
            raise
        except httpx.HTTPStatusError as e:
            logger.error(f"qwenpaw HTTP error: {e.response.status_code} {e.response.text[:500]}")
            raise
        except Exception as e:
            logger.error(f"qwenpaw request failed: {str(e)}")
            raise
