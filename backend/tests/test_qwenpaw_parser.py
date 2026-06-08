"""Tests for qwenpaw integration modules."""
import pytest
from unittest.mock import AsyncMock, patch


class TestPayloadBuilder:
    """Test payload builder functions."""

    def test_build_resume_screening_payload(self):
        from app.integrations.qwenpaw.payload_builder import build_resume_screening_payload

        payload = build_resume_screening_payload(
            position_type="sales",
            candidate={"name": "张三"},
            resume_text="简历文本",
        )

        assert payload["agent"] == "sales"
        assert payload["task_type"] == "resume_screening"
        assert payload["input"]["resume_text"] == "简历文本"

    def test_build_interview_evaluation_payload(self):
        from app.integrations.qwenpaw.payload_builder import build_interview_evaluation_payload

        payload = build_interview_evaluation_payload(
            position_type="development",
            round_type="first",
            candidate={"name": "张三"},
            resume_report="## 报告",
            interview_transcript="面试文本",
        )

        assert payload["agent"] == "development"
        assert payload["task_type"] == "interview_evaluation"
        assert payload["round_type"] == "first"
        assert payload["input"]["interview_transcript"] == "面试文本"

    def test_build_revision_payload(self):
        from app.integrations.qwenpaw.payload_builder import build_revision_payload

        payload = build_revision_payload(
            position_type="sales",
            target_type="resume",
            original_report="原始报告",
            original_result_json={"score": 80},
            user_feedback="评分偏低",
            history_messages=[{"role": "user", "content": "hello"}],
        )

        assert payload["task_type"] == "revision"
        assert payload["input"]["user_feedback"] == "评分偏低"
        assert len(payload["input"]["history_messages"]) == 1


@pytest.mark.asyncio
class TestQwenpawClient:
    """Test qwenpaw HTTP client."""

    async def test_client_success(self):
        from app.integrations.qwenpaw.client import QwenpawClient

        client = QwenpawClient(base_url="http://test:8088", timeout_seconds=30)

        with patch("httpx.AsyncClient") as mock_client:
            mock_instance = AsyncMock()
            mock_instance.post.return_value = MagicMock(
                status_code=200,
                json=lambda: {"result": "ok"},
                raise_for_status=lambda: None,
            )
            mock_client.return_value.__aenter__.return_value = mock_instance

            result = await client.run("/test", {"key": "value"})
            assert result == {"result": "ok"}

    async def test_client_with_auth(self):
        from app.integrations.qwenpaw.client import QwenpawClient

        client = QwenpawClient(base_url="http://test:8088", api_key="secret-key")

        with patch("httpx.AsyncClient") as mock_client:
            mock_instance = AsyncMock()
            mock_instance.post.return_value = MagicMock(
                status_code=200,
                json=lambda: {"ok": True},
                raise_for_status=lambda: None,
            )
            mock_client.return_value.__aenter__.return_value = mock_instance

            await client.run("/test", {})

            # Verify auth header was set
            call_kwargs = mock_instance.post.call_args[1]
            assert call_kwargs["headers"]["Authorization"] == "Bearer secret-key"


class TestOutputSchema:
    """Test output schema models."""

    def test_resume_screening_schema(self):
        from app.integrations.qwenpaw.output_schema import ResumeScreeningResult

        result = ResumeScreeningResult(
            classification="白名单",
            total_score=85,
            highlights=["经验丰富"],
        )

        assert result.classification == "白名单"
        assert result.total_score == 85
        assert len(result.highlights) == 1
        assert result.task_type == "resume_screening"

    def test_interview_evaluation_schema(self):
        from app.integrations.qwenpaw.output_schema import InterviewEvaluationResult

        result = InterviewEvaluationResult(
            round_type="first",
            recommendation="建议通过",
            total_score=78,
        )

        assert result.round_type == "first"
        assert result.recommendation == "建议通过"
        assert result.total_score == 78
