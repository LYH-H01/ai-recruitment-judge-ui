import logging
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from typing import Optional, Any
import httpx
from app.core.config import settings
from app.core.security import get_current_user
from app.models.user import User

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/skills", tags=["技能管理"])


class SkillUpdate(BaseModel):
    name: str
    content: str


def get_qwenpaw_client() -> httpx.AsyncClient:
    """Create an httpx client pointing to the qwenpaw service."""
    return httpx.AsyncClient(
        base_url=settings.qwenpaw_base_url.rstrip("/"),
        timeout=settings.qwenpaw_timeout_seconds,
    )


def _extract_error_detail(response: httpx.Response) -> str:
    """Try to extract a readable error detail from a qwenpaw error response."""
    try:
        err_detail = response.json().get("detail", str(response.text[:200]))
        if isinstance(err_detail, dict):
            return "; ".join(f"{k}={v}" for k, v in err_detail.items())
        elif isinstance(err_detail, list):
            return "; ".join(
                d.get("msg", str(d)) if isinstance(d, dict) else str(d)
                for d in err_detail
            )
        else:
            return str(err_detail)
    except Exception:
        return response.text[:200]


def _find_skill(skills: list[dict], name: str) -> Optional[dict]:
    """Find a skill by name in the skills list."""
    for s in skills:
        if s.get("name") == name:
            return s
    return None


@router.get("")
async def list_skills(current_user: User = Depends(get_current_user)):
    """Fetch all skills from qwenpaw service."""
    async with get_qwenpaw_client() as client:
        try:
            response = await client.get("/api/skills")
            response.raise_for_status()
            skills = response.json()
            # Sort: enabled first, then by name
            skills.sort(key=lambda s: (not s.get("enabled", False), s.get("name", "")))
            return skills
        except httpx.TimeoutException:
            logger.error("qwenpaw skills request timed out")
            raise HTTPException(status_code=504, detail="AI 服务超时，请稍后重试")
        except httpx.HTTPStatusError as e:
            detail = _extract_error_detail(e.response)
            logger.error(f"qwenpaw HTTP error: {e.response.status_code} - {detail}")
            raise HTTPException(status_code=502, detail=f"AI 服务返回错误: {detail}")
        except Exception as e:
            logger.error(f"Failed to fetch skills: {str(e)}")
            raise HTTPException(status_code=502, detail=f"无法连接到 AI 服务: {str(e)}")


def _build_upsert_payload(
    skill_name: str,
    content: str,
    existing: Optional[dict] = None,
) -> dict:
    """Build the payload for creating/updating a skill on qwenpaw.

    Preserves existing metadata (scripts, references, config, etc.)
    that the qwenpaw API manages alongside the content.
    """
    payload: dict[str, Any] = {"name": skill_name, "content": content}

    if existing:
        # Preserve fields that are managed server-side
        for field in ("scripts", "references", "enabled", "channels", "tags", "config", "emoji"):
            if field in existing and existing[field] is not None:
                payload[field] = existing[field]

    return payload


@router.post("")
async def save_skill(skill: SkillUpdate, current_user: User = Depends(get_current_user)):
    """Create or update a skill on qwenpaw service.

    qwenpaw's POST /api/skills is create-only, so updating an existing
    skill requires: GET existing metadata → DELETE → POST with preserved data.
    """
    async with get_qwenpaw_client() as client:
        try:
            # Step 1: Try direct POST (works for new skills)
            payload = _build_upsert_payload(skill.name, skill.content)
            response = await client.post("/api/skills", json=payload)
            response.raise_for_status()
            result = response.json()
            logger.info(f"Skill '{skill.name}' created successfully")
            return {"created": True, "name": skill.name, **result}

        except httpx.HTTPStatusError as e:
            if e.response.status_code in (409, 422):
                try:
                    err_body = e.response.json()
                    err_detail = err_body.get("detail", {})
                    if isinstance(err_detail, dict) and err_detail.get("reason") == "conflict":
                        logger.info(f"Skill '{skill.name}' exists, fetching metadata for update...")

                        # Step 2: Fetch current skills list to get existing metadata
                        list_resp = await client.get("/api/skills")
                        existing = None
                        if list_resp.status_code == 200:
                            all_skills = list_resp.json()
                            existing = _find_skill(all_skills, skill.name)

                        # Step 3: Delete existing skill
                        del_resp = await client.delete(f"/api/skills/{skill.name}")
                        if del_resp.status_code not in (200, 204, 404):
                            logger.warning(f"Delete returned unexpected status {del_resp.status_code}")

                        # Step 4: Re-create with updated content + preserved metadata
                        upsert_payload = _build_upsert_payload(skill.name, skill.content, existing)
                        create_resp = await client.post("/api/skills", json=upsert_payload)
                        create_resp.raise_for_status()
                        result = create_resp.json()
                        logger.info(f"Skill '{skill.name}' updated successfully")
                        return {"updated": True, "name": skill.name, **result}
                except Exception:
                    pass

            # Not a conflict or couldn't handle — report the original error
            detail = _extract_error_detail(e.response)
            logger.error(f"qwenpaw save skill HTTP error: {e.response.status_code} - {detail}")
            raise HTTPException(status_code=502, detail=f"保存失败: {detail}")

        except httpx.TimeoutException:
            logger.error("qwenpaw save skill request timed out")
            raise HTTPException(status_code=504, detail="AI 服务超时，请稍后重试")

        except Exception as e:
            logger.error(f"Failed to save skill: {str(e)}")
            raise HTTPException(status_code=502, detail=f"无法连接到 AI 服务: {str(e)}")
