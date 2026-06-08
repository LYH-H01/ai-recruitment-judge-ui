from fastapi import APIRouter
from app.api.v1 import candidates, resumes, interviews, revisions, ai_tasks, files, auth, skills

api_router = APIRouter()

api_router.include_router(auth.router, prefix="/v1", tags=["认证"])
api_router.include_router(candidates.router, prefix="/v1", tags=["候选人"])
api_router.include_router(resumes.router, prefix="/v1", tags=["简历"])
api_router.include_router(interviews.router, prefix="/v1", tags=["面试"])
api_router.include_router(revisions.router, prefix="/v1", tags=["修正"])
api_router.include_router(ai_tasks.router, prefix="/v1", tags=["AI任务"])
api_router.include_router(files.router, prefix="/v1", tags=["文件"])
api_router.include_router(skills.router, prefix="/v1", tags=["技能管理"])
