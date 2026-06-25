from datetime import datetime
from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.ext.asyncio import AsyncSession
from pydantic import BaseModel, Field
from typing import Optional
from app.db.session import get_db
from app.models.user import User
from app.core.security import (
    verify_password, create_access_token, get_password_hash,
    get_current_user, require_role, DEPARTMENT_POSITION_MAP,
)
from app.services.audit_service import AuditService
from sqlalchemy import select

router = APIRouter(prefix="/auth", tags=["认证"])


class LoginRequest(BaseModel):
    username: str = Field(..., min_length=1)
    password: str = Field(..., min_length=1)


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"


class UserCreateRequest(BaseModel):
    username: str = Field(..., min_length=2, max_length=64)
    password: str = Field(..., min_length=6, max_length=128)
    display_name: str = ""
    role: str = "hr"
    department: str = ""  # 销售 / 交付 / 研发（HR账号必填）


class UserUpdateRequest(BaseModel):
    display_name: Optional[str] = None
    is_active: Optional[bool] = None


class UserResponse(BaseModel):
    id: int
    username: str
    display_name: str
    role: str
    department: str
    leader_id: Optional[int] = None
    is_active: bool
    created_at: Optional[datetime] = None

    model_config = {"from_attributes": True}


class CurrentUserResponse(BaseModel):
    id: int
    username: str
    display_name: str
    role: str
    department: str
    leader_id: Optional[int] = None
    is_active: bool

    model_config = {"from_attributes": True}


@router.post("/login", response_model=TokenResponse)
async def login(req: LoginRequest, db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(User).where(User.username == req.username))
    user = result.scalar_one_or_none()
    if not user or not verify_password(req.password, user.hashed_password):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="用户名或密码错误")
    if not user.is_active:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="账户已禁用")
    token = create_access_token({
        "sub": str(user.id),
        "role": user.role,
        "username": user.username,
        "department": user.department,
    })

    # 审计日志：记录登录
    audit = AuditService(db)
    await audit.user_login(user.id, user.username)

    return TokenResponse(access_token=token)


@router.get("/me", response_model=CurrentUserResponse)
async def get_me(current_user: User = Depends(get_current_user)):
    """获取当前登录用户的信息。"""
    return current_user


@router.post("/users", response_model=UserResponse)
async def create_user(
    req: UserCreateRequest,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_role("superadmin", "team_leader")),
):
    """创建用户（仅 superadmin / team_leader 可操作）。"""
    # 校验用户名唯一
    result = await db.execute(select(User).where(User.username == req.username))
    if result.scalar_one_or_none():
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="用户名已存在")

    # 校验角色合法性
    valid_roles = {"hr", "team_leader"}
    if req.role not in valid_roles:
        raise HTTPException(status_code=400, detail="只能创建 hr 或 team_leader 角色")

    # 如果是 HR，必须指定部门
    if req.role == "hr":
        if req.department not in DEPARTMENT_POSITION_MAP:
            raise HTTPException(
                status_code=400,
                detail=f"HR 账号必须指定有效部门: {'/'.join(DEPARTMENT_POSITION_MAP.keys())}",
            )
    elif req.role == "team_leader":
        # team_leader 也必须指定部门
        if req.department not in DEPARTMENT_POSITION_MAP:
            raise HTTPException(
                status_code=400,
                detail=f"组长账号必须指定有效部门: {'/'.join(DEPARTMENT_POSITION_MAP.keys())}",
            )

    # 查找对应部门的组长（自动关联）
    leader_id = None
    if req.role == "hr":
        leader_result = await db.execute(
            select(User).where(User.role == "team_leader", User.department == req.department, User.is_active == True)
        )
        leader = leader_result.scalar_one_or_none()
        if not leader:
            raise HTTPException(
                status_code=400,
                detail=f"部门 '{req.department}' 没有对应的组长，请先创建组长账号",
            )
        leader_id = leader.id

    # 如果是 team_leader 则校验不能由另一个 team_leader 创建
    if req.role == "team_leader" and current_user.role != "superadmin":
        raise HTTPException(status_code=403, detail="只有超级管理员才能创建组长账号")

    user = User(
        username=req.username,
        hashed_password=get_password_hash(req.password),
        display_name=req.display_name or req.username,
        role=req.role,
        department=req.department,
        leader_id=leader_id,
    )
    db.add(user)
    await db.commit()
    await db.refresh(user)

    # 审计日志：记录创建用户
    audit = AuditService(db)
    await audit.user_create(
        current_user.id, user.id,
        {"username": user.username, "role": user.role, "department": user.department},
    )

    return user


@router.get("/users", response_model=list[UserResponse])
async def list_users(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_role("superadmin", "team_leader")),
):
    """获取用户列表。team_leader 只能看到本部门的 HR。"""
    query = select(User)

    if current_user.role == "team_leader":
        # 组长只能看到本部门的 HR
        query = query.where(
            User.department == current_user.department,
            User.role == "hr",
        )

    query = query.order_by(User.created_at.desc())
    result = await db.execute(query)
    users = result.scalars().all()
    return users


@router.patch("/users/{user_id}", response_model=UserResponse)
async def update_user(
    user_id: int,
    req: UserUpdateRequest,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_role("superadmin")),
):
    """更新用户信息（仅 superadmin）。"""
    result = await db.execute(select(User).where(User.id == user_id))
    user = result.scalar_one_or_none()
    if not user:
        raise HTTPException(status_code=404, detail="用户不存在")

    update_data = req.model_dump(exclude_unset=True)
    before = {"is_active": user.is_active, "display_name": user.display_name}
    for key, value in update_data.items():
        setattr(user, key, value)

    await db.commit()
    await db.refresh(user)

    # 审计日志：记录用户更新
    audit = AuditService(db)
    await audit.user_update(
        current_user.id, user.id,
        before,
        {"is_active": user.is_active, "display_name": user.display_name},
    )

    return user
