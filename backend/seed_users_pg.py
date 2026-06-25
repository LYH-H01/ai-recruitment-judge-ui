"""为 PostgreSQL 创建/修复默认账号（幂等，可重复执行）。
用法: python seed_users_pg.py
"""
import asyncio
from passlib.context import CryptContext
from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession, async_sessionmaker
from app.core.config import settings

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")

ACCOUNTS = [
    {"username": "admin",         "password": "admin123",  "display_name": "超级管理员", "role": "superadmin", "department": "管理"},
    {"username": "sales_lead",    "password": "lead123456","display_name": "销售组长",   "role": "team_leader", "department": "销售"},
    {"username": "delivery_lead", "password": "lead123456","display_name": "交付组长",   "role": "team_leader", "department": "交付"},
    {"username": "dev_lead",      "password": "lead123456","display_name": "研发组长",   "role": "team_leader", "department": "研发"},
]


async def seed():
    # 构建 async 连接 URL（复用 session.py 的逻辑）
    raw_url = settings.database_url
    if raw_url.startswith("sqlite"):
        print("错误：当前配置使用的是 SQLite，请确认 .env 中已配置 PostgreSQL")
        return

    async_db_url = raw_url.replace("postgresql+psycopg://", "postgresql+asyncpg://")
    async_db_url = async_db_url.replace("postgresql://", "postgresql+asyncpg://")

    engine = create_async_engine(async_db_url, pool_pre_ping=True)
    SessionLocal = async_sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)

    async with SessionLocal() as session:
        from sqlalchemy import text

        for acct in ACCOUNTS:
            # 检查是否已存在
            result = await session.execute(
                text("SELECT id, role, department FROM users WHERE username = :username"),
                {"username": acct["username"]},
            )
            row = result.fetchone()
            if row:
                # 修复角色/部门
                updates = []
                params = {}
                if row[1] != acct["role"]:
                    updates.append("role = :role")
                    params["role"] = acct["role"]
                if row[2] != acct["department"]:
                    updates.append("department = :dept")
                    params["dept"] = acct["department"]
                if updates:
                    params["id"] = row[0]
                    await session.execute(
                        text(f"UPDATE users SET {', '.join(updates)} WHERE id = :id"),
                        params,
                    )
                    print(f"  ~ 修复 {acct['username']}: {', '.join(updates)}")
                else:
                    print(f"  [OK] {acct['username']} 已存在 (id={row[0]})")
            else:
                hashed = pwd_context.hash(acct["password"])
                await session.execute(
                    text(
                        "INSERT INTO users (username, hashed_password, display_name, role, department, is_active) "
                        "VALUES (:username, :hashed, :display_name, :role, :department, 1)"
                    ),
                    {
                        "username": acct["username"],
                        "hashed": hashed,
                        "display_name": acct["display_name"],
                        "role": acct["role"],
                        "department": acct["department"],
                    },
                )
                print(f"  + 创建 {acct['username']} ({acct['display_name']})")

        await session.commit()

    await engine.dispose()
    print("\n默认账号:")
    for acct in ACCOUNTS:
        print(f"  {acct['username']:15s} / {acct['password']:15s}  ({acct['display_name']})")


if __name__ == "__main__":
    asyncio.run(seed())
