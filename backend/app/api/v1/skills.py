import logging
from typing import Any, Optional

import httpx
from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel

from app.core.config import settings
from app.core.security import DEPARTMENT_POSITION_MAP, get_current_user
from app.integrations.qwenpaw.agents import normalize_position_type, resolve_display_agent_id, resolve_qwenpaw_agent_id
from app.models.user import User

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/skills", tags=["技能管理"])


class SkillUpdate(BaseModel):
    name: str
    content: str
    source_name: str = ""
    position_type: str = ""


def _qwenpaw_headers(agent_id: str) -> dict[str, str]:
    agent_id = agent_id.removeprefix("AI-")
    headers = {"X-Agent-Id": agent_id}
    if settings.qwenpaw_api_key:
        headers["Authorization"] = f"Bearer {settings.qwenpaw_api_key}"
    return headers


def get_qwenpaw_client() -> httpx.AsyncClient:
    return httpx.AsyncClient(
        base_url=settings.qwenpaw_base_url.rstrip("/"),
        timeout=min(settings.qwenpaw_timeout_seconds, 20),
    )


def _resolve_position_type(requested: str, current_user: User) -> str:
    if requested:
        return normalize_position_type(requested)
    if current_user.department in DEPARTMENT_POSITION_MAP:
        return normalize_position_type(DEPARTMENT_POSITION_MAP[current_user.department])
    return "development"


def _extract_error_detail(response: httpx.Response) -> str:
    try:
        err_detail = response.json().get("detail", str(response.text[:200]))
        if isinstance(err_detail, dict):
            return "; ".join(f"{k}={v}" for k, v in err_detail.items())
        if isinstance(err_detail, list):
            return "; ".join(
                d.get("msg", str(d)) if isinstance(d, dict) else str(d)
                for d in err_detail
            )
        return str(err_detail)
    except Exception:
        return response.text[:200]


def _sort_skills(data: Any) -> Any:
    if isinstance(data, dict) and isinstance(data.get("skills"), list):
        data = data["skills"]
    elif isinstance(data, dict) and data.get("name"):
        data = [data]
    if isinstance(data, list):
        data.sort(key=lambda s: (not s.get("enabled", False), s.get("name", "")))
    return data


@router.get("")
async def list_skills(
    position_type: str = Query("", description="sales / delivery / development"),
    current_user: User = Depends(get_current_user),
):
    """Fetch skills for the mapped QwenPaw agent."""
    resolved_position = _resolve_position_type(position_type, current_user)
    agent_id = resolve_qwenpaw_agent_id(resolved_position)
    display_agent_id = resolve_display_agent_id(resolved_position)

    async with get_qwenpaw_client() as client:
        try:
            response = await client.get("/api/skills", headers=_qwenpaw_headers(agent_id))
            response.raise_for_status()
            skills = _sort_skills(response.json())
            return {
                "position_type": resolved_position,
                "agent_id": display_agent_id,
                "qwenpaw_agent_id": agent_id,
                "skills": skills,
            }
        except httpx.TimeoutException:
            logger.error("qwenpaw skills request timed out: agent=%s", agent_id)
            raise HTTPException(status_code=504, detail="AI 服务超时，请稍后重试")
        except httpx.HTTPStatusError as e:
            detail = _extract_error_detail(e.response)
            logger.error("qwenpaw skills HTTP error: agent=%s status=%s detail=%s", agent_id, e.response.status_code, detail)
            raise HTTPException(status_code=502, detail=f"AI 服务返回错误: {detail}")
        except Exception as e:
            logger.error("Failed to fetch skills: agent=%s error=%s", agent_id, str(e))
            raise HTTPException(status_code=502, detail=f"无法连接到 AI 服务: {str(e)}")


def _build_save_payload(skill: SkillUpdate) -> dict[str, str]:
    return {
        "name": skill.name,
        "source_name": skill.source_name or skill.name,
        "content": skill.content,
        "skill_name": skill.name,
    }


async def _save_skill_to_qwenpaw(skill: SkillUpdate, current_user: User) -> dict[str, Any]:
    resolved_position = _resolve_position_type(skill.position_type, current_user)
    agent_id = resolve_qwenpaw_agent_id(resolved_position)
    display_agent_id = resolve_display_agent_id(resolved_position)

    async with get_qwenpaw_client() as client:
        try:
            payload = _build_save_payload(skill)
            response = await client.put(
                "/api/skills/save",
                headers=_qwenpaw_headers(agent_id),
                json=payload,
            )
            response.raise_for_status()
            result = response.json() if response.content else {}
            logger.info("Skill '%s' saved through qwenpaw agent '%s'", skill.name, agent_id)
            return {
                "updated": True,
                "name": skill.name,
                "position_type": resolved_position,
                "agent_id": display_agent_id,
                "qwenpaw_agent_id": agent_id,
                **result,
            }
        except httpx.TimeoutException:
            logger.error("qwenpaw save skill request timed out: agent=%s skill=%s", agent_id, skill.name)
            raise HTTPException(status_code=504, detail="AI 服务超时，请稍后重试")
        except httpx.HTTPStatusError as e:
            detail = _extract_error_detail(e.response)
            logger.error("qwenpaw save skill HTTP error: agent=%s skill=%s status=%s detail=%s", agent_id, skill.name, e.response.status_code, detail)
            raise HTTPException(status_code=502, detail=f"保存失败: {detail}")
        except Exception as e:
            logger.error("Failed to save skill: agent=%s skill=%s error=%s", agent_id, skill.name, str(e))
            raise HTTPException(status_code=502, detail=f"无法连接到 AI 服务: {str(e)}")


@router.put("/save")
async def save_skill(
    skill: SkillUpdate,
    current_user: User = Depends(get_current_user),
):
    """Save SKILL.md through QwenPaw's official save API."""
    return await _save_skill_to_qwenpaw(skill, current_user)


@router.post("")
async def save_skill_compat(
    skill: SkillUpdate,
    current_user: User = Depends(get_current_user),
):
    """Backward-compatible save endpoint used by the existing frontend."""
    return await _save_skill_to_qwenpaw(skill, current_user)


@router.post("/{skill_name}/{action}")
async def set_skill_enabled(
    skill_name: str,
    action: str,
    position_type: str = Query("", description="sales / delivery / development"),
    current_user: User = Depends(get_current_user),
):
    if action not in {"enable", "disable"}:
        raise HTTPException(status_code=400, detail="action must be enable or disable")

    resolved_position = _resolve_position_type(position_type, current_user)
    agent_id = resolve_qwenpaw_agent_id(resolved_position)
    display_agent_id = resolve_display_agent_id(resolved_position)

    async with get_qwenpaw_client() as client:
        try:
            response = await client.post(
                f"/api/skills/{skill_name}/{action}",
                headers=_qwenpaw_headers(agent_id),
            )
            response.raise_for_status()
            result = response.json() if response.content else {}
            return {
                "name": skill_name,
                "action": action,
                "position_type": resolved_position,
                "agent_id": display_agent_id,
                "qwenpaw_agent_id": agent_id,
                **result,
            }
        except httpx.HTTPStatusError as e:
            detail = _extract_error_detail(e.response)
            raise HTTPException(status_code=502, detail=f"操作失败: {detail}")
        except Exception as e:
            raise HTTPException(status_code=502, detail=f"无法连接到 AI 服务: {str(e)}")
