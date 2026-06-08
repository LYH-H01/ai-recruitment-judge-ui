from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func, or_, desc
from app.db.session import get_db
from app.models.candidate import Candidate
from app.models.resume import Resume
from app.models.interview import Interview
from app.models.evaluation_version import EvaluationVersion
from app.schemas.candidate import (
    CandidateCreate, CandidateUpdate, CandidateResponse,
    CandidateListResponse, CandidateTimelineResponse, TimelineEvent,
)
from app.core.exceptions import NotFoundError
from app.core.security import get_password_hash
from app.models.user import User

router = APIRouter(prefix="/candidates", tags=["候选人"])


@router.post("", response_model=CandidateResponse, status_code=201)
async def create_candidate(data: CandidateCreate, db: AsyncSession = Depends(get_db)):
    candidate = Candidate(**data.model_dump())
    db.add(candidate)
    await db.commit()
    await db.refresh(candidate)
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

    query = select(
        Candidate,
        latest_resume_subq.c.classification,
        latest_resume_subq.c.total_score,
    ).outerjoin(
        latest_resume_subq,
        (Candidate.id == latest_resume_subq.c.candidate_id) & (latest_resume_subq.c.rn == 1)
    )
    count_query = select(func.count(Candidate.id))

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
        cand = row[0] if hasattr(row, '_mapping') else row[0]
        classification_val = row.classification if hasattr(row, 'classification') else (row[1] if len(row) > 1 else "")
        score_val = row.total_score if hasattr(row, 'total_score') else (row[2] if len(row) > 2 else None)
        resp = CandidateResponse.model_validate(cand)
        resp.classification = classification_val or ""
        resp.total_score = score_val
        items.append(resp)

    return CandidateListResponse(
        items=items,
        total=total,
        page=page,
        page_size=page_size,
    )


@router.get("/{candidate_id}", response_model=CandidateResponse)
async def get_candidate(candidate_id: int, db: AsyncSession = Depends(get_db)):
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
    classification_val = row.classification if hasattr(row, 'classification') else (row[1] if len(row) > 1 else "")
    score_val = row.total_score if hasattr(row, 'total_score') else (row[2] if len(row) > 2 else None)

    resp = CandidateResponse.model_validate(cand)
    resp.classification = classification_val or ""
    resp.total_score = score_val
    return resp


@router.delete("/{candidate_id}", status_code=204)
async def delete_candidate(candidate_id: int, db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(Candidate).where(Candidate.id == candidate_id))
    candidate = result.scalar_one_or_none()
    if not candidate:
        raise NotFoundError("候选人未找到")
    # Manually delete related records (SQLite ignores FK ON DELETE CASCADE in some setups)
    # Delete related resumes
    resumes_to_delete = await db.execute(select(Resume).where(Resume.candidate_id == candidate_id))
    for r in resumes_to_delete.scalars().all():
        await db.delete(r)
    # Delete related interviews
    interviews_to_delete = await db.execute(select(Interview).where(Interview.candidate_id == candidate_id))
    for iv in interviews_to_delete.scalars().all():
        await db.delete(iv)
    # Delete related evaluation versions
    evals_to_delete = await db.execute(select(EvaluationVersion).where(EvaluationVersion.candidate_id == candidate_id))
    for ev in evals_to_delete.scalars().all():
        await db.delete(ev)
    await db.delete(candidate)
    await db.commit()


@router.patch("/{candidate_id}", response_model=CandidateResponse)
async def update_candidate(candidate_id: int, data: CandidateUpdate, db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(Candidate).where(Candidate.id == candidate_id))
    candidate = result.scalar_one_or_none()
    if not candidate:
        raise NotFoundError("候选人未找到")
    update_data = data.model_dump(exclude_unset=True)
    for key, value in update_data.items():
        setattr(candidate, key, value)
    await db.commit()
    await db.refresh(candidate)
    return candidate


@router.get("/{candidate_id}/timeline", response_model=CandidateTimelineResponse)
async def get_candidate_timeline(candidate_id: int, db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(Candidate).where(Candidate.id == candidate_id))
    candidate = result.scalar_one_or_none()
    if not candidate:
        raise NotFoundError("候选人未找到")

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
async def init_seed_data(db: AsyncSession = Depends(get_db)):
    """Seed demo data for development/testing."""
    # Check if already seeded
    result = await db.execute(select(func.count(Candidate.id)))
    if result.scalar() and result.scalar() > 0:
        return {"status": "skipped", "message": "数据库已有数据，跳过初始化"}

    # Create admin user
    admin = User(
        username="admin",
        hashed_password=get_password_hash("admin123"),
        display_name="管理员",
        role="admin",
    )
    db.add(admin)
    await db.flush()

    sample_candidates = [
        Candidate(
            name="王明", phone="13800001001", email="wangming@example.com",
            gender="男", age=32, city="北京", current_company="华为技术",
            target_position="高级销售经理", position_type="sales",
            source="Boss直聘", status="resume_screened",
        ),
        Candidate(
            name="李芳", phone="13800001002", email="lifang@example.com",
            gender="女", age=28, city="上海", current_company="阿里巴巴",
            target_position="交付总监", position_type="delivery",
            source="猎头推荐", status="interview_first",
        ),
        Candidate(
            name="张伟", phone="13800001003", email="zhangwei@example.com",
            gender="男", age=35, city="深圳", current_company="腾讯科技",
            target_position="技术合伙人", position_type="development",
            source="内推", status="interview_second",
        ),
        Candidate(
            name="赵丽", phone="13800001004", email="zhaoli@example.com",
            gender="女", age=26, city="杭州", current_company="字节跳动",
            target_position="销售经理", position_type="sales",
            source="Boss直聘", status="new",
        ),
        Candidate(
            name="陈强", phone="13800001005", email="chenqiang@example.com",
            gender="男", age=30, city="广州", current_company="网易",
            target_position="交付经理", position_type="delivery",
            source="招聘会", status="resume_uploaded",
        ),
        Candidate(
            name="刘洋", phone="13800001006", email="liuyang@example.com",
            gender="男", age=33, city="成都", current_company="美团",
            target_position="高级JAVA工程师", position_type="development",
            source="拉勾网", status="hired",
        ),
        Candidate(
            name="孙婷", phone="13800001007", email="sunting@example.com",
            gender="女", age=29, city="北京", current_company="京东",
            target_position="销售总监", position_type="sales",
            source="猎头推荐", status="rejected",
        ),
    ]

    for c in sample_candidates:
        db.add(c)
    await db.flush()

    # Add sample resumes for some candidates
    sample_resumes = [
        Resume(
            candidate_id=1, raw_text="王明，10年销售经验，历任华为、中兴销售经理...",
            position_type="sales", classification="白名单", recommendation="强烈推荐",
            total_score=88, ai_report_markdown="## 简历分析报告\n\n**候选人**: 王明\n**分类**: 白名单\n**综合评分**: 88分\n\n### 评分维度\n- 兴趣: 18/20\n- 狼性: 19/20\n- 情商: 17/20\n- 搞成铁杆: 16/20\n- AI能力: 18/20\n\n### 亮点\n- 10年大客户销售经验\n- 连续3年超额完成业绩指标\n- 有团队管理经验",
        ),
        Resume(
            candidate_id=2, raw_text="李芳，8年交付管理经验，PMP认证...",
            position_type="delivery", classification="白名单", recommendation="推荐",
            total_score=82, ai_report_markdown="## 简历分析报告\n\n**候选人**: 李芳\n**分类**: 白名单\n**综合评分**: 82分\n\n### 评分维度\n- 项目管理: 18/20\n- 客户沟通: 17/20\n- 团队协作: 16/20\n- 风险控制: 16/20\n- 行业经验: 15/20",
        ),
        Resume(
            candidate_id=3, raw_text="张伟，12年技术研发经验，架构师...",
            position_type="development", classification="灰名单", recommendation="待定",
            total_score=72, ai_report_markdown="## 简历分析报告\n\n**候选人**: 张伟\n**分类**: 灰名单\n**综合评分**: 72分\n\n### 评分维度\n- 技术深度: 17/20\n- 系统设计: 16/20\n- 团队管理: 14/20\n- 业务理解: 13/20\n- 创新能力: 12/20\n\n### 风险点\n- 技术栈较传统\n- 管理经验不足",
        ),
        Resume(
            candidate_id=6, raw_text="刘洋，5年JAVA开发经验，熟悉微服务架构...",
            position_type="development", classification="白名单", recommendation="强烈推荐",
            total_score=90, ai_report_markdown="## 简历分析报告\n\n**候选人**: 刘洋\n**分类**: 白名单\n**综合评分**: 90分\n\n### 评分维度\n- 技术能力: 19/20\n- 项目经验: 18/20\n- 学习能力: 18/20\n- 团队协作: 17/20\n- 沟通表达: 18/20",
        ),
        Resume(
            candidate_id=7, raw_text="孙婷，6年销售经验，曾在京东担任销售经理...",
            position_type="sales", classification="黑名单", recommendation="不推荐",
            total_score=45, ai_report_markdown="## 简历分析报告\n\n**候选人**: 孙婷\n**分类**: 黑名单\n**综合评分**: 45分\n\n### 风险点\n- 频繁跳槽(4年换5家公司)\n- 业绩数据不透明\n- 行业口碑存疑",
        ),
    ]

    for r in sample_resumes:
        db.add(r)
    await db.flush()

    # Update candidates status for those with analyzed resumes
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
            interviewer="张经理", transcript_text="面试记录：李芳同学在交付管理方面经验丰富...",
            recommendation="建议进入复试", total_score=78, status="completed",
            ai_report_markdown="## 初试评价报告\n\n**候选人**: 李芳\n**轮次**: 初试\n**综合评分**: 78分\n\n### 评分维度\n- 专业能力: 20/25\n- 沟通表达: 19/25\n- 逻辑思维: 20/25\n- 文化匹配: 19/25\n\n### 建议\n建议进入复试，进一步考察团队管理能力。",
        ),
        Interview(
            candidate_id=3, round_type="first", round_name="初试",
            interviewer="王技术总监", transcript_text="技术面试记录：张伟同学技术基础扎实...",
            recommendation="建议通过", total_score=82, status="completed",
            ai_report_markdown="## 初试评价报告\n\n**候选人**: 张伟\n**轮次**: 初试\n**综合评分**: 82分\n\n### 评分维度\n- 技术能力: 22/25\n- 系统设计: 20/25\n- 问题解决: 21/25\n- 团队协作: 19/25\n\n### 建议\n技术能力符合要求，建议进入复试。",
        ),
        Interview(
            candidate_id=3, round_type="second", round_name="复试",
            interviewer="刘CTO", transcript_text="复试记录：深入讨论了系统架构设计...",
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
            "users": 1,
            "candidates": len(sample_candidates),
            "resumes": len(sample_resumes),
            "interviews": len(sample_interviews),
        },
    }
