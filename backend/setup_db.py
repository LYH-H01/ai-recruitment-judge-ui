"""一键初始化数据库：迁移旧表 → 创建种子账号 → 修复旧数据。
安全可重复执行（幂等）。

运行方式: python setup_db.py
"""
import os
import sqlite3
from passlib.context import CryptContext

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")
DB_PATH = os.path.join(os.path.dirname(__file__), "data.db")

SEED_ACCOUNTS = [
    {"username": "admin",         "password": "admin123",  "display_name": "超级管理员", "role": "superadmin", "department": "管理"},
    {"username": "sales_lead",    "password": "lead123456","display_name": "销售组长",   "role": "team_leader", "department": "销售"},
    {"username": "delivery_lead", "password": "lead123456","display_name": "交付组长",   "role": "team_leader", "department": "交付"},
    {"username": "dev_lead",      "password": "lead123456","display_name": "研发组长",   "role": "team_leader", "department": "研发"},
]


def main():
    if not os.path.exists(DB_PATH):
        print(f"数据库不存在 ({DB_PATH})，启动后端后会自动创建，请先启动一次后端。")
        return

    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    print("=" * 50)
    print("1/3  迁移表结构（添加新字段）")
    print("=" * 50)

    # --- User 表 ---
    cursor.execute("PRAGMA table_info(users)")
    user_cols = {c[1] for c in cursor.fetchall()}
    if "department" not in user_cols:
        cursor.execute("ALTER TABLE users ADD COLUMN department VARCHAR(32) DEFAULT ''")
        print("  + users.department")
    if "leader_id" not in user_cols:
        cursor.execute("ALTER TABLE users ADD COLUMN leader_id INTEGER DEFAULT NULL")
        print("  + users.leader_id")

    # --- Candidate 表 ---
    cursor.execute("PRAGMA table_info(candidates)")
    cand_cols = {c[1] for c in cursor.fetchall()}
    if "creator_id" not in cand_cols:
        cursor.execute("ALTER TABLE candidates ADD COLUMN creator_id INTEGER DEFAULT NULL")
        print("  + candidates.creator_id")

    conn.commit()

    # =========================================================
    print("=" * 50)
    print("2/3  创建 / 修复种子账号")
    print("=" * 50)
    for acct in SEED_ACCOUNTS:
        cursor.execute("SELECT id, role, department FROM users WHERE username = ?", (acct["username"],))
        row = cursor.fetchone()
        if row:
            # 修复角色和部门（如果原来不对）
            updates = []
            if row[1] != acct["role"]:
                updates.append(f"role='{acct['role']}'")
            if row[2] != acct["department"]:
                updates.append(f"department='{acct['department']}'")
            if updates:
                sql = f"UPDATE users SET {', '.join(updates)} WHERE id=?"
                cursor.execute(sql, (row[0],))
                print(f"  ~ 修复 {acct['username']}: {', '.join(updates)}")
            else:
                print(f"  [OK] {acct['username']} 已存在且正确 (id={row[0]})")
        else:
            hashed = pwd_context.hash(acct["password"])
            cursor.execute(
                "INSERT INTO users (username, hashed_password, display_name, role, department, is_active) "
                "VALUES (?, ?, ?, ?, ?, 1)",
                (acct["username"], hashed, acct["display_name"], acct["role"], acct["department"]),
            )
            print(f"  + 创建 {acct['username']} ({acct['display_name']})")

    conn.commit()

    # =========================================================
    print("=" * 50)
    print("3/3  修复旧候选人数据")
    print("=" * 50)

    # 将 creator_id IS NULL 的旧候选人设置为超级管理员创建
    cursor.execute("SELECT id FROM users WHERE role='superadmin' LIMIT 1")
    admin_row = cursor.fetchone()
    if admin_row:
        admin_id = admin_row[0]
        cursor.execute("SELECT COUNT(*) FROM candidates WHERE creator_id IS NULL")
        count = cursor.fetchone()[0]
        if count > 0:
            cursor.execute("UPDATE candidates SET creator_id=? WHERE creator_id IS NULL", (admin_id,))
            print(f"  ~ 更新 {count} 条旧候选人记录，creator_id 设为 {admin_id} (超级管理员)")
        else:
            print("  [OK] 所有候选人已有 creator_id")

    conn.commit()
    conn.close()

    print("=" * 50)
    print("[OK] 初始化完成!")
    print()
    print("默认账号密码:")
    print("  admin         / admin123     (超级管理员)")
    print("  sales_lead    / lead123456   (销售组长)")
    print("  delivery_lead / lead123456   (交付组长)")
    print("  dev_lead      / lead123456   (研发组长)")
    print()
    print("启动后端后，访问 /api/v1/candidates/init 可初始化演示候选人数据。")


if __name__ == "__main__":
    main()
