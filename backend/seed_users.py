"""创建默认账号（超级管理员 + 3个组长）。
运行方式: python seed_users.py
"""
import sqlite3
import os
from passlib.context import CryptContext

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")
DB_PATH = os.path.join(os.path.dirname(__file__), "data.db")

ACCOUNTS = [
    {
        "username": "admin",
        "password": "admin123",
        "display_name": "超级管理员",
        "role": "superadmin",
        "department": "管理",
    },
    {
        "username": "sales_lead",
        "password": "lead123456",
        "display_name": "销售组长",
        "role": "team_leader",
        "department": "销售",
    },
    {
        "username": "delivery_lead",
        "password": "lead123456",
        "display_name": "交付组长",
        "role": "team_leader",
        "department": "交付",
    },
    {
        "username": "dev_lead",
        "password": "lead123456",
        "display_name": "研发组长",
        "role": "team_leader",
        "department": "研发",
    },
]


def seed():
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()

    for acct in ACCOUNTS:
        cursor.execute("SELECT id FROM users WHERE username = ?", (acct["username"],))
        existing = cursor.fetchone()
        if existing:
            print(f"  {acct['username']} 已存在 (id={existing[0]})")
            continue

        hashed = pwd_context.hash(acct["password"])
        cursor.execute(
            "INSERT INTO users (username, hashed_password, display_name, role, department, is_active) "
            "VALUES (?, ?, ?, ?, ?, 1)",
            (acct["username"], hashed, acct["display_name"], acct["role"], acct["department"]),
        )
        print(f"  + 创建 {acct['username']} ({acct['display_name']})")

    conn.commit()
    conn.close()
    print("种子账号初始化完成!")


if __name__ == "__main__":
    seed()
