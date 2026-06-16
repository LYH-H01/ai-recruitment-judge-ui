import httpx
import json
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

    def _timeout(self) -> httpx.Timeout:
        total = max(float(self.timeout_seconds), 1.0)
        connect = min(10.0, total)
        return httpx.Timeout(total, connect=connect)

    async def run(self, endpoint: str, payload: dict) -> dict:
        """Send a request to qwenpaw and return parsed JSON response."""
        headers = {"Content-Type": "application/json"}
        if self.api_key:
            headers["Authorization"] = f"Bearer {self.api_key}"

        url = f"{self.base_url}{endpoint}"
        logger.info(f"Calling qwenpaw: POST {url}")

        try:
            async with httpx.AsyncClient(timeout=self._timeout()) as client:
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

    def console_chat(self, agent_id: str, payload: dict) -> dict:
        """Call QwenPaw console chat and collect its SSE text output."""
        headers = {
            "Content-Type": "application/json",
            "Accept": "text/event-stream",
            "X-Agent-Id": agent_id,
        }
        if self.api_key:
            headers["Authorization"] = f"Bearer {self.api_key}"

        url = f"{self.base_url}/api/console/chat"
        logger.info("Calling qwenpaw console chat: POST %s agent=%s", url, agent_id)

        events: list[str] = []
        output_text = ""

        try:
            with httpx.Client(timeout=self._timeout()) as client:
                with client.stream("POST", url, json=payload, headers=headers) as response:
                    if response.is_error:
                        error_body = response.read().decode(response.encoding or "utf-8", errors="replace")
                        raise httpx.HTTPStatusError(
                            f"QwenPaw console chat failed: HTTP {response.status_code} {error_body[:500]}",
                            request=response.request,
                            response=response,
                        )
                    for line in response.iter_lines():
                        if not line or not line.startswith("data:"):
                            continue

                        data = line.removeprefix("data:").strip()
                        if not data or data == "[DONE]":
                            continue

                        events.append(data)
                        text = _extract_sse_text(data)
                        if text:
                            output_text = _merge_stream_text(output_text, text)

            output_text = output_text.strip()
            if not output_text and events:
                output_text = "\n".join(events).strip()

            return {
                "agent_id": agent_id,
                "text": output_text,
                "events": events,
            }
        except httpx.TimeoutException:
            logger.error("qwenpaw console chat timed out after %ss", self.timeout_seconds)
            raise
        except httpx.HTTPStatusError as e:
            logger.error("qwenpaw console chat HTTP error: %s", str(e))
            raise
        except Exception as e:
            logger.error("qwenpaw console chat failed: %s", str(e))
            raise

    def upload_file(self, agent_id: str, file_path: str, filename: str) -> dict:
        """Upload a file to QwenPaw console upload API and return its metadata."""
        headers = {"X-Agent-Id": agent_id}
        if self.api_key:
            headers["Authorization"] = f"Bearer {self.api_key}"

        url = f"{self.base_url}/api/console/upload"
        logger.info("Uploading file to qwenpaw: POST %s agent=%s filename=%s", url, agent_id, filename)

        try:
            with httpx.Client(timeout=self._timeout()) as client:
                with open(file_path, "rb") as f:
                    response = client.post(
                        url,
                        headers=headers,
                        files={"file": (filename, f)},
                    )
                response.raise_for_status()
                return response.json()
        except httpx.TimeoutException:
            logger.error("qwenpaw file upload timed out after %ss", self.timeout_seconds)
            raise
        except httpx.HTTPStatusError as e:
            logger.error("qwenpaw file upload HTTP error: %s %s", e.response.status_code, e.response.text[:500])
            raise
        except Exception as e:
            logger.error("qwenpaw file upload failed: %s", str(e))
            raise


def _extract_sse_text(data: str) -> str:
    try:
        payload = json.loads(data)
    except json.JSONDecodeError:
        return data

    # Only extract text from type="text" content events (actual output tokens).
    # Skip reasoning (chain-of-thought), message lifecycle, and response lifecycle events.
    if payload.get("type") != "text":
        return ""

    return _extract_text_from_json(payload)


def _merge_stream_text(current: str, incoming: str) -> str:
    """Merge QwenPaw text events.

    Some console events contain the full accumulated answer, while others may be
    token deltas. Treat a longer prefix match as a full snapshot; otherwise
    append only the new delta.
    """
    if not current:
        return incoming
    if incoming == current or current.endswith(incoming):
        return current
    if incoming.startswith(current):
        return incoming
    return current + incoming


def _extract_text_from_json(value) -> str:
    if isinstance(value, str):
        return value

    if isinstance(value, list):
        return "".join(_extract_text_from_json(item) for item in value)

    if not isinstance(value, dict):
        return ""

    for key in ("delta", "content", "text", "answer", "output", "response", "result", "data"):
        text = _extract_text_from_json(value.get(key))
        if text:
            return text

    message = value.get("message")
    if isinstance(message, dict):
        text = _extract_text_from_json(message.get("content"))
        if text:
            return text
    elif isinstance(message, str):
        return message

    choices = value.get("choices")
    if isinstance(choices, list):
        return "".join(_extract_text_from_json(choice) for choice in choices)

    return ""
