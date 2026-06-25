from fastapi import APIRouter, Depends, Query, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func, or_, desc, delete as sa_delete, case, and_
from app.db.session import get_db
from app.models.candidate import Candidate
from app.models.resume import Resume
from app.models.interview import Interview
from app.models.evaluation_version import EvaluationVersion
from app.models.ai_task import AiTask
from app.models.file_asset import FileAsset
from app.models.revision import RevisionMessage, RevisionSession
from app.models.user import User
from app.schemas.candidate import (
    CandidateCreate, CandidateUpdate, CandidateResponse,
    CandidateListResponse, CandidateTimelineResponse, TimelineEvent,
)
from app.core.exceptions import NotFoundError
from app.core.security import (
    get_current_user, require_role, DEPARTMENT_POSITION_MAP,
)
from app.core.security import get_password_hash
from app.core.permissions import check_candidate_permission
from app.services.audit_service import AuditService

router = APIRouter(prefix="/candidates", tags=["候选人"])


def _build_permission_filter(current_user: User):
    """根据用户角色构建候选人查询的权限过滤条件。"""
    if current_user.role == "superadmin":
        return None  # 超级管理员 - 无过滤
    elif current_user.role == "team_leader":
        # 组长 - 只看本部门的候选人
        position = DEPARTMENT_POSITION_MAP.get(current_user.department)
        return Candidate.position_type == position if position else Candidate.id == 0
    else:
        # HR - 只看自己创建的
        return Candidate.creator_id == current_user.id



@router.post("", response_model=CandidateResponse, status_code=201)
async def create_candidate(
    data: CandidateCreate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """创建候选人。自动设置创建者和岗位类型。"""
    candidate = Candidate(**data.model_dump())
    candidate.creator_id = current_user.id
    # 根据用户部门自动设置岗位类型
    if current_user.department in DEPARTMENT_POSITION_MAP:
        candidate.position_type = DEPARTMENT_POSITION_MAP[current_user.department]
    db.add(candidate)
    await db.commit()
    await db.refresh(candidate)

    # 审计日志
    audit = AuditService(db)
    await audit.candidate_create(
        current_user.id, candidate.id,
        {"name": candidate.name, "position_type": candidate.position_type},
    )

    return candidate


@router.get("", response_model=CandidateListResponse)
async def list_candidates(
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    position_type: str = Query("", description="岗位类型筛选"),
    status: str = Query("", description="状态筛选"),
    classification: str = Query("", description="简历分类筛选"),
    keyword: str = Query("", description="搜索姓名/手机号/公司"),
    sort_by: str = Query("updated_at", description="排序字段"),
    sort_order: str = Query("desc", description="排序方向"),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    # Build subquery for latest resume per candidate
    latest_resume_subq = (
        select(
            Resume.candidate_id,
            Resume.classification,
            Resume.total_score,
            func.row_number().over(
                partition_by=Resume.candidate_id,
                order_by=desc(Resume.created_at),
            ).label("rn")
        )
        .subquery()
    )

    resume_stats_subq = (
        select(
            Resume.candidate_id,
            func.count(Resume.id).label("resume_count"),
            func.coalesce(
                func.sum(
                    case(
                        (and_(Resume.ai_report_markdown.is_not(None), Resume.ai_report_markdown != ""), 1),
                        else_=0,
                    )
                ),
                0,
            ).label("resume_report_count"),
        )
        .group_by(Resume.candidate_id)
        .subquery()
    )

    interview_stats_subq = (
        select(
            Interview.candidate_id,
            func.count(Interview.id).label("interview_count"),
            func.coalesce(
                func.sum(
                    case(
                        (and_(Interview.ai_report_markdown.is_not(None), Interview.ai_report_markdown != ""), 1),
                        else_=0,
                    )
                ),
                0,
            ).label("interview_report_count"),
        )
        .group_by(Interview.candidate_id)
        .subquery()
    )

    latest_interview_subq = (
        select(
            Interview.candidate_id,
            Interview.round_name.label("latest_interview_round"),
            func.row_number().over(
                partition_by=Interview.candidate_id,
                order_by=desc(Interview.created_at),
            ).label("rn"),
        )
        .subquery()
    )

    query = select(
        Candidate,
        latest_resume_subq.c.classification,
        latest_resume_subq.c.total_score,
        func.coalesce(resume_stats_subq.c.resume_count, 0).label("resume_count"),
        func.coalesce(resume_stats_subq.c.resume_report_count, 0).label("resume_report_count"),
        func.coalesce(interview_stats_subq.c.interview_count, 0).label("interview_count"),
        func.coalesce(interview_stats_subq.c.interview_report_count, 0).label("interview_report_count"),
        func.coalesce(latest_interview_subq.c.latest_interview_round, "").label("latest_interview_round"),
    ).outerjoin(
        latest_resume_subq,
        (Candidate.id == latest_resume_subq.c.candidate_id) & (latest_resume_subq.c.rn == 1)
    ).outerjoin(
        resume_stats_subq,
        Candidate.id == resume_stats_subq.c.candidate_id,
    ).outerjoin(
        interview_stats_subq,
        Candidate.id == interview_stats_subq.c.candidate_id,
    ).outerjoin(
        latest_interview_subq,
        (Candidate.id == latest_interview_subq.c.candidate_id) & (latest_interview_subq.c.rn == 1),
    )
    count_query = select(func.count(Candidate.id))

    # 权限过滤
    permission_filter = _build_permission_filter(current_user)
    if permission_filter is not None:
        query = query.where(permission_filter)
        count_query = count_query.where(permission_filter)

    if position_type:
        query = query.where(Candidate.position_type == position_type)
        count_query = count_query.where(Candidate.position_type == position_type)
    if status:
        query = query.where(Candidate.status == status)
        count_query = count_query.where(Candidate.status == status)
    if classification:
        query = query.where(latest_resume_subq.c.classification == classification)
    if keyword:
        keyword_filter = or_(
            Candidate.name.ilike(f"%{keyword}%"),
            Candidate.phone.ilike(f"%{keyword}%"),
            Candidate.current_company.ilike(f"%{keyword}%"),
        )
        query = query.where(keyword_filter)
        count_query = count_query.where(keyword_filter)

    total_result = await db.execute(count_query)
    total = total_result.scalar() or 0

    sort_column = getattr(Candidate, sort_by, Candidate.updated_at)
    if sort_order == "asc":
        query = query.order_by(sort_column.asc())
    else:
        query = query.order_by(sort_column.desc())

    query = query.offset((page - 1) * page_size).limit(page_size)
    result = await db.execute(query)
    rows = result.all()

    items = []
    for row in rows:
        mapping = row._mapping if hasattr(row, "_mapping") else None
        cand = mapping[Candidate] if mapping and Candidate in mapping else row[0]
        classification_val = mapping["classification"] if mapping else (row[1] if len(row) > 1 else "")
        score_val = mapping["total_score"] if mapping else (row[2] if len(row) > 2 else None)
        resume_count_val = mapping["resume_count"] if mapping else 0
        resume_report_count_val = mapping["resume_report_count"] if mapping else 0
        interview_count_val = mapping["interview_count"] if mapping else 0
        interview_report_count_val = mapping["interview_report_count"] if mapping else 0
        latest_interview_round_val = mapping["latest_interview_round"] if mapping else ""
        resp = CandidateResponse.model_validate(cand)
        resp.classification = classification_val or ""
        resp.total_score = score_val
        resp.resume_count = int(resume_count_val or 0)
        resp.resume_report_count = int(resume_report_count_val or 0)
        resp.interview_count = int(interview_count_val or 0)
        resp.interview_report_count = int(interview_report_count_val or 0)
        resp.latest_interview_round = latest_interview_round_val or ""
        items.append(resp)

    return CandidateListResponse(
        items=items,
        total=total,
        page=page,
        page_size=page_size,
    )


@router.get("/{candidate_id}", response_model=CandidateResponse)
async def get_candidate(
    candidate_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    # Get candidate with latest resume info
    latest_resume_subq = (
        select(
            Resume.classification,
            Resume.total_score,
            func.row_number().over(
                partition_by=Resume.candidate_id,
                order_by=desc(Resume.created_at),
            ).label("rn")
        )
        .where(Resume.candidate_id == candidate_id)
        .subquery()
    )

    query = select(
        Candidate,
        latest_resume_subq.c.classification,
        latest_resume_subq.c.total_score,
    ).outerjoin(
        latest_resume_subq,
        latest_resume_subq.c.rn == 1
    ).where(Candidate.id == candidate_id)

    result = await db.execute(query)
    row = result.one_or_none()
    if not row:
        raise NotFoundError("候选人未找到")

    cand = row[0] if hasattr(row, '_mapping') else row[0]

    # 权限校验
    check_candidate_permission(current_user, cand)

    classification_val = row.classification if hasattr(row, 'classification') else (row[1] if len(row) > 1 else "")
    score_val = row.total_score if hasattr(row, 'total_score') else (row[2] if len(row) > 2 else None)

    resp = CandidateResponse.model_validate(cand)
    resp.classification = classification_val or ""
    resp.total_score = score_val
    return resp


@router.delete("/{candidate_id}", status_code=204)
async def delete_candidate(
    candidate_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    result = await db.execute(select(Candidate).where(Candidate.id == candidate_id))
    candidate = result.scalar_one_or_none()
    if not candidate:
        raise NotFoundError("候选人未找到")

    # 权限校验
    check_candidate_permission(current_user, candidate)

    # 审计日志：记录删除前的候选人信息
    audit = AuditService(db)
    await audit.candidate_delete(
        current_user.id, candidate.id,
        {"name": candidate.name, "position_type": candidate.position_type, "status": candidate.status},
    )

    # Manually delete related records. The models do not define cascade
    # relationships, so clear all candidate-owned rows before deleting candidate.
    session_result = await db.execute(
        select(RevisionSession.id).where(RevisionSession.candidate_id == candidate_id)
    )
    session_ids = list(session_result.scalars().all())
    if session_ids:
        await db.execute(
            sa_delete(RevisionMessage).where(RevisionMessage.session_id.in_(session_ids))
        )

    await db.execute(sa_delete(RevisionSession).where(RevisionSession.candidate_id == candidate_id))
    await db.execute(sa_delete(AiTask).where(AiTask.candidate_id == candidate_id))
    await db.execute(sa_delete(EvaluationVersion).where(EvaluationVersion.candidate_id == candidate_id))
    await db.execute(sa_delete(Interview).where(Interview.candidate_id == candidate_id))
    await db.execute(sa_delete(Resume).where(Resume.candidate_id == candidate_id))
    await db.execute(sa_delete(FileAsset).where(FileAsset.candidate_id == candidate_id))
    await db.delete(candidate)
    await db.commit()


@router.patch("/{candidate_id}", response_model=CandidateResponse)
async def update_candidate(
    candidate_id: int,
    data: CandidateUpdate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    result = await db.execute(select(Candidate).where(Candidate.id == candidate_id))
    candidate = result.scalar_one_or_none()
    if not candidate:
        raise NotFoundError("候选人未找到")

    # 权限校验
    check_candidate_permission(current_user, candidate)

    update_data = data.model_dump(exclude_unset=True)
    before = {"name": candidate.name, "status": candidate.status, "position_type": candidate.position_type}
    for key, value in update_data.items():
        setattr(candidate, key, value)
    await db.commit()
    await db.refresh(candidate)

    # 审计日志
    audit = AuditService(db)
    after = {"name": candidate.name, "status": candidate.status, "position_type": candidate.position_type}
    await audit.candidate_update(current_user.id, candidate.id, before, after)

    return candidate


@router.get("/{candidate_id}/timeline", response_model=CandidateTimelineResponse)
async def get_candidate_timeline(
    candidate_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    result = await db.execute(select(Candidate).where(Candidate.id == candidate_id))
    candidate = result.scalar_one_or_none()
    if not candidate:
        raise NotFoundError("候选人未找到")

    # 权限校验
    check_candidate_permission(current_user, candidate)

    events = []
    events.append(TimelineEvent(
        id=0, action="created", target_type="candidate", target_id=candidate.id,
        description="创建候选人档案", created_at=candidate.created_at,
    ))

    # Get resume events
    resume_result = await db.execute(
        select(Resume).where(Resume.candidate_id == candidate_id).order_by(Resume.created_at)
    )
    for r in resume_result.scalars().all():
        events.append(TimelineEvent(
            id=r.id, action="resume_uploaded", target_type="resume", target_id=r.id,
            description="上传简历", created_at=r.created_at,
        ))
        if r.total_score is not None:
            events.append(TimelineEvent(
                id=r.id + 1000, action="resume_screened", target_type="resume", target_id=r.id,
                description=f"简历AI分析完成 - 分类: {r.classification}, 评分: {r.total_score}",
                created_at=r.updated_at,
            ))

    # Get interview events
    interview_result = await db.execute(
        select(Interview).where(Interview.candidate_id == candidate_id).order_by(Interview.created_at)
    )
    for iv in interview_result.scalars().all():
        events.append(TimelineEvent(
            id=iv.id + 2000, action=f"interview_{iv.round_type}", target_type="interview", target_id=iv.id,
            description=f"{iv.round_name}面试记录已创建", created_at=iv.created_at,
        ))
        if iv.total_score is not None:
            events.append(TimelineEvent(
                id=iv.id + 3000, action=f"interview_{iv.round_type}_evaluated", target_type="interview", target_id=iv.id,
                description=f"{iv.round_name}AI评价完成 - 评分: {iv.total_score}", created_at=iv.updated_at,
            ))

    events.sort(key=lambda e: e.created_at)
    return CandidateTimelineResponse(candidate_id=candidate_id, events=events)


@router.post("/init", status_code=201)
async def init_seed_data(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_role("superadmin")),
):
    """初始化演示候选人数据。种子账号需先通过 setup_db.py 创建。"""
    # Check if candidates already exist
    existing_count = await db.execute(select(func.count(Candidate.id)))
    if existing_count.scalar() and existing_count.scalar() > 0:
        return {"status": "skipped", "message": "数据库中已有候选人数据，跳过初始化"}

    # 查找超级管理员作为创建者
    result = await db.execute(select(User).where(User.role == "superadmin").limit(1))
    admin = result.scalar_one_or_none()
    if not admin:
        return {"status": "error", "message": "未找到超级管理员账号，请先运行 python setup_db.py"}

    # 创建示例候选人（关联到超级管理员）
    sample_candidates = [
        Candidate(
            name="王明", phone="13800001001", email="wangming@example.com",
            gender="男", age=32, city="北京", current_company="华为技术",
            target_position="高级销售经理", position_type="sales",
            source="Boss直聘", status="resume_screened", creator_id=admin.id,
        ),
        Candidate(
            name="李芳", phone="13800001002", email="lifang@example.com",
            gender="女", age=28, city="上海", current_company="阿里巴巴",
            target_position="交付总监", position_type="delivery",
            source="猎头推荐", status="interview_first", creator_id=admin.id,
        ),
        Candidate(
            name="张伟", phone="13800001003", email="zhangwei@example.com",
            gender="男", age=35, city="深圳", current_company="腾讯科技",
            target_position="技术合伙人", position_type="development",
            source="内推", status="interview_second", creator_id=admin.id,
        ),
        Candidate(
            name="赵丽", phone="13800001004", email="zhaoli@example.com",
            gender="女", age=26, city="杭州", current_company="字节跳动",
            target_position="销售经理", position_type="sales",
            source="Boss直聘", status="new", creator_id=admin.id,
        ),
        Candidate(
            name="陈强", phone="13800001005", email="chenqiang@example.com",
            gender="男", age=30, city="广州", current_company="网易",
            target_position="交付经理", position_type="delivery",
            source="招聘会", status="resume_uploaded", creator_id=admin.id,
        ),
        Candidate(
            name="刘洋", phone="13800001006", email="liuyang@example.com",
            gender="男", age=33, city="成都", current_company="美团",
            target_position="高级JAVA工程师", position_type="development",
            source="拉勾网", status="hired", creator_id=admin.id,
        ),
        Candidate(
            name="孙婷", phone="13800001007", email="sunting@example.com",
            gender="女", age=29, city="北京", current_company="京东",
            target_position="销售总监", position_type="sales",
            source="猎头推荐", status="rejected", creator_id=admin.id,
        ),
    ]

    for c in sample_candidates:
        db.add(c)
    await db.flush()

    # Add sample resumes
    sample_resumes = [
        Resume(
            candidate_id=1, raw_text="王明，10年销售经验...",
            position_type="sales", classification="白名单", recommendation="强烈推荐",
            total_score=88, ai_report_markdown="## 简历分析报告\n\n**候选人**: 王明\n**分类**: 白名单\n**综合评分**: 88分",
        ),
        Resume(
            candidate_id=2, raw_text="李芳，8年交付管理经验...",
            position_type="delivery", classification="白名单", recommendation="推荐",
            total_score=82, ai_report_markdown="## 简历分析报告\n\n**候选人**: 李芳\n**分类**: 白名单\n**综合评分**: 82分",
        ),
        Resume(
            candidate_id=3, raw_text="张伟，12年技术研发经验...",
            position_type="development", classification="灰名单", recommendation="待定",
            total_score=72, ai_report_markdown="## 简历分析报告\n\n**候选人**: 张伟\n**分类**: 灰名单\n**综合评分**: 72分",
        ),
        Resume(
            candidate_id=6, raw_text="刘洋，5年JAVA开发经验...",
            position_type="development", classification="白名单", recommendation="强烈推荐",
            total_score=90, ai_report_markdown="## 简历分析报告\n\n**候选人**: 刘洋\n**分类**: 白名单\n**综合评分**: 90分",
        ),
        Resume(
            candidate_id=7, raw_text="孙婷，6年销售经验...",
            position_type="sales", classification="黑名单", recommendation="不推荐",
            total_score=45, ai_report_markdown="## 简历分析报告\n\n**候选人**: 孙婷\n**分类**: 黑名单\n**综合评分**: 45分",
        ),
    ]

    for r in sample_resumes:
        db.add(r)
    await db.flush()

    # Update candidates status
    for r in sample_resumes:
        if r.total_score is not None:
            cand_result = await db.execute(select(Candidate).where(Candidate.id == r.candidate_id))
            cand = cand_result.scalar_one()
            if cand.status in ("new", "resume_uploaded", "resume_screened"):
                cand.status = "resume_screened"

    # Add sample interviews
    sample_interviews = [
        Interview(
            candidate_id=2, round_type="first", round_name="初试",
            interviewer="张经理", transcript_text="面试记录...",
            recommendation="建议进入复试", total_score=78, status="completed",
        ),
        Interview(
            candidate_id=3, round_type="first", round_name="初试",
            interviewer="王技术总监", transcript_text="技术面试记录...",
            recommendation="建议通过", total_score=82, status="completed",
        ),
        Interview(
            candidate_id=3, round_type="second", round_name="复试",
            interviewer="刘CTO", transcript_text="复试记录...",
            status="pending",
        ),
    ]

    for iv in sample_interviews:
        db.add(iv)
    await db.commit()

    return {
        "status": "seeded",
        "message": "初始化成功",
        "data": {
            "candidates": len(sample_candidates),
            "resumes": len(sample_resumes),
            "interviews": len(sample_interviews),
        },
    }
