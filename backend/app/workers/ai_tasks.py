import asyncio
import json
import logging
import httpx
from sqlalchemy import create_engine, select, func
from sqlalchemy.orm import Session
from app.workers.celery_app import celery_app
from app.core.config import settings
from app.models.evaluation_version import EvaluationVersion

logger = logging.getLogger(__name__)

DEEPSEEK_API_URL = "https://api.deepseek.com/chat/completions"
DEEPSEEK_API_KEY = "sk-1a52148de5654085ba4acaab73eaeb49"
DEEPSEEK_MODEL = "deepseek-chat"

# QwenPaw agent ID mapping by position type
QWENPAW_AGENTS = {
    "sales": "ZUSAez",
    "development": "oq8ygz",
    "delivery": "FwsvT4",
}


def _fetch_agent_soul(agent_id: str) -> str:
    """Fetch the agent's SOUL.md from QwenPaw to use as system prompt."""
    try:
        qwenpaw_base = settings.qwenpaw_base_url.rstrip("/")
        ws_path = f"/root/.qwenpaw/workspaces/{agent_id}"
        resp = httpx.get(
            f"{qwenpaw_base}/api/workspace/files/SOUL.md?workspace={ws_path}",
            timeout=10,
        )
        if resp.status_code == 200:
            data = resp.json()
            content = data.get("content", "")
            if content:
                logger.info(f"Loaded SOUL.md for agent '{agent_id}' ({len(content)} chars)")
                return content
        logger.warning(f"SOUL.md not found for agent '{agent_id}', using default prompt")
    except Exception as e:
        logger.warning(f"Failed to fetch SOUL.md for agent '{agent_id}': {e}")
    return ""


def _call_deepseek(system_prompt: str, user_prompt: str) -> dict:
    """Call DeepSeek API directly with system + user prompt."""
    import httpx
    resp = httpx.post(
        DEEPSEEK_API_URL,
        headers={
            "Authorization": f"Bearer {DEEPSEEK_API_KEY}",
            "Content-Type": "application/json",
        },
        json={
            "model": DEEPSEEK_MODEL,
            "messages": [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
            "temperature": 0.3,
            "max_tokens": 8192,
        },
        timeout=180,
    )
    resp.raise_for_status()
    result = resp.json()
    content = result["choices"][0]["message"]["content"]
    # Try to extract JSON from markdown code block if present
    content = content.strip()
    if content.startswith("```"):
        content = content.split("\n", 1)[-1]
        content = content.rsplit("```", 1)[0].strip()
    # If content is empty or not JSON, try to find JSON in the text
    try:
        return json.loads(content)
    except (json.JSONDecodeError, ValueError):
        # Try to find a JSON object in the content
        import re
        json_match = re.search(r'\{.*\}', content, re.DOTALL)
        if json_match:
            try:
                return json.loads(json_match.group())
            except (json.JSONDecodeError, ValueError):
                pass
        # If all else fails, wrap the content as a report
        logger.warning(f"Could not parse DeepSeek response as JSON, wrapping raw content")
        return {
            "classification": "灰名单",
            "recommendation": "待定",
            "total_score": 60,
            "report_markdown": content,
            "scores": [],
        }

def _create_evaluation_version(
    db: Session,
    candidate_id: int,
    target_type: str,
    target_id: int,
    source: str,
    result_json: str,
    report_markdown: str,
    change_reason: str = "",
    created_by: int | None = None,
    input_snapshot_json: str = "",
) -> EvaluationVersion:
    """Sync version of evaluation_service.create_version for Celery worker."""
    result = db.execute(
        select(func.coalesce(func.max(EvaluationVersion.version_no), 0))
        .where(
            EvaluationVersion.candidate_id == candidate_id,
            EvaluationVersion.target_type == target_type,
            EvaluationVersion.target_id == target_id,
        )
    )
    max_version = result.scalar() or 0

    version = EvaluationVersion(
        candidate_id=candidate_id,
        target_type=target_type,
        target_id=target_id,
        version_no=max_version + 1,
        source=source,
        input_snapshot_json=input_snapshot_json,
        result_json=result_json,
        report_markdown=report_markdown,
        change_reason=change_reason,
        created_by=created_by,
    )
    db.add(version)
    db.commit()
    db.refresh(version)
    return version


@celery_app.task(bind=True, max_retries=3, default_retry_delay=30)
def process_ai_task(self, task_id: int):
    """Execute an AI task by calling DeepSeek API directly."""
    engine = create_engine(settings.database_url.replace("+psycopg", "+psycopg2").replace("+asyncpg", "+psycopg2"))

    with Session(engine) as db:
        from app.models.ai_task import AiTask
        from app.models.candidate import Candidate
        from app.models.resume import Resume
        from app.models.interview import Interview
        from app.integrations.qwenpaw.result_parser import (
            parse_resume_screening_result,
            parse_interview_evaluation_result,
        )

        result = db.execute(select(AiTask).where(AiTask.id == task_id))
        task = result.scalar_one_or_none()
        if not task:
            logger.error(f"Task {task_id} not found")
            return

        try:
            task.status = "running"
            db.commit()

            candidate_result = db.execute(select(Candidate).where(Candidate.id == task.candidate_id))
            candidate = candidate_result.scalar_one()
            candidate_dict = {"name": candidate.name, "phone": candidate.phone, "email": candidate.email}

            if task.task_type == "resume_screening":
                resume_result = db.execute(select(Resume).where(Resume.id == task.target_id))
                resume = resume_result.scalar_one()

                position_type = task.position_type or resume.position_type or "development"
                agent_id = QWENPAW_AGENTS.get(position_type, "ZUSAez")

                # Fetch agent's SOUL.md as system prompt
                soul_prompt = _fetch_agent_soul(agent_id)

                position_cn = {"sales": "销售", "delivery": "交付", "development": "研发"}.get(position_type, position_type)

                system_prompt = (soul_prompt + f"""

【强制输出格式】你必须严格按照以下JSON格式返回最终结果，不要包含任何其他文字：
{{
    "classification": "白名单 | 灰名单 | 黑名单",
    "recommendation": "强烈推荐 | 推荐 | 待定 | 不推荐",
    "total_score": 0-100的整数分数,
    "report_markdown": "完整的AI分析报告（Markdown格式）",
    "scores": [
        {{"name": "评估维度名称", "score": 分数, "max_score": 满分, "comment": "评语"}}
    ]
}}""") if soul_prompt else f"""你是一位专业的AI招聘审美官，专注于{position_cn}岗位的简历筛选和评估。

请严格按照以下JSON格式返回分析结果，不要包含任何其他文字：
{{
    "classification": "白名单 | 灰名单 | 黑名单",
    "recommendation": "强烈推荐 | 推荐 | 待定 | 不推荐",
    "total_score": 0-100的整数分数,
    "report_markdown": "完整的AI分析报告（Markdown格式）",
    "scores": [
        {{"name": "评估维度名称", "score": 分数, "max_score": 满分, "comment": "评语"}}
    ]
}}"""

                user_prompt = f"""请分析以下{position_cn}岗位候选人的简历：

候选人信息：
- 姓名：{candidate_dict['name']}
- 电话：{candidate_dict['phone']}
- 邮箱：{candidate_dict['email']}

简历内容：
{resume.raw_text[:10000]}

请给出详细的筛选评估报告。"""

                task.request_payload_json = json.dumps({
                    "model": DEEPSEEK_MODEL,
                    "system": system_prompt,
                    "user": user_prompt,
                }, ensure_ascii=False)
                db.commit()

                response = _call_deepseek(system_prompt, user_prompt)
                task.response_payload_json = json.dumps(response, ensure_ascii=False)

                parsed = parse_resume_screening_result(response)
                task.normalized_result_json = json.dumps(parsed, ensure_ascii=False)

                resume.classification = parsed.get("classification", resume.classification)
                resume.recommendation = parsed.get("recommendation", resume.recommendation)
                resume.total_score = parsed.get("total_score", resume.total_score) or resume.total_score
                resume.ai_result_json = task.normalized_result_json
                resume.ai_report_markdown = parsed.get("report_markdown", "")
                candidate.status = "resume_screened"

                _create_evaluation_version(
                    db=db, candidate_id=candidate.id, target_type="resume", target_id=resume.id,
                    source="ai", result_json=task.normalized_result_json,
                    report_markdown=parsed.get("report_markdown", ""),
                    input_snapshot_json=json.dumps({"payload": {"system": system_prompt, "user": user_prompt}}, ensure_ascii=False),
                )

            elif task.task_type == "interview_evaluation":
                interview_result = db.execute(select(Interview).where(Interview.id == task.target_id))
                interview = interview_result.scalar_one()

                resume_result = db.execute(
                    select(Resume).where(Resume.candidate_id == task.candidate_id).order_by(Resume.created_at.desc())
                )
                latest_resume = resume_result.scalars().first()
                resume_report = latest_resume.ai_report_markdown if latest_resume else ""

                position_type = task.position_type or ""
                agent_id = QWENPAW_AGENTS.get(position_type, "ZUSAez")
                soul_prompt = _fetch_agent_soul(agent_id)

                round_type = task.round_type or interview.round_type or "first"
                round_name = {"first": "初试", "second": "复试", "final": "终试"}.get(round_type, round_type)

                system_prompt = (soul_prompt + f"""

【强制输出格式】你必须严格按照以下JSON格式返回最终结果，不要包含任何其他文字：
{{
    "recommendation": "建议通过 | 建议进入复试 | 待定 | 不推荐",
    "total_score": 0-100的整数分数,
    "report_markdown": "完整的AI评价报告（Markdown格式）",
    "scores": [
        {{"name": "评估维度名称", "score": 分数, "max_score": 满分, "comment": "评语"}}
    ]
}}""") if soul_prompt else f"""你是一位专业的AI招聘审美官，负责对面试记录进行评价。

请严格按照以下JSON格式返回评价结果，不要包含任何其他文字：
{{
    "recommendation": "建议通过 | 建议进入复试 | 待定 | 不推荐",
    "total_score": 0-100的整数分数,
    "report_markdown": "完整的AI评价报告（Markdown格式）",
    "scores": [
        {{"name": "评估维度名称", "score": 分数, "max_score": 满分, "comment": "评语"}}
    ]
}}"""

                user_prompt = f"""请评价以下{round_name}面试记录：

候选人信息：
- 姓名：{candidate_dict['name']}
- 电话：{candidate_dict['phone']}

简历摘要：
{resume_report[:2000]}

面试记录：
{interview.transcript_text[:10000]}

请给出详细的面试评价报告。"""

                task.request_payload_json = json.dumps({
                    "model": DEEPSEEK_MODEL,
                    "system": system_prompt,
                    "user": user_prompt,
                }, ensure_ascii=False)
                db.commit()

                response = _call_deepseek(system_prompt, user_prompt)
                task.response_payload_json = json.dumps(response, ensure_ascii=False)

                parsed = parse_interview_evaluation_result(response)
                task.normalized_result_json = json.dumps(parsed, ensure_ascii=False)

                interview.recommendation = parsed.get("recommendation", interview.recommendation)
                interview.total_score = parsed.get("total_score", interview.total_score) or interview.total_score
                interview.ai_result_json = task.normalized_result_json
                interview.ai_report_markdown = parsed.get("report_markdown", "")
                interview.status = "completed"

                _create_evaluation_version(
                    db=db, candidate_id=candidate.id, target_type="interview", target_id=interview.id,
                    source="ai", result_json=task.normalized_result_json,
                    report_markdown=parsed.get("report_markdown", ""),
                    input_snapshot_json=json.dumps({"payload": {"system": system_prompt, "user": user_prompt}}, ensure_ascii=False),
                )

            task.status = "success"
            db.commit()
            logger.info(f"Task {task_id} completed successfully")

        except Exception as e:
            logger.error(f"Task {task_id} failed: {str(e)}")
            task.status = "failed"
            task.error_message = str(e)
            db.commit()
            raise self.retry(exc=e)
