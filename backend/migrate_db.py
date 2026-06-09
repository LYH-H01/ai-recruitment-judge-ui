"""数据库迁移脚本：为已有数据库添加新字段。

运行方式：python migrate_db.py
"""
import sqlite3
import os

DB_PATH = os.path.join(os.path.dirname(__file__), "data.db")


def migrate():
    if not os.path.exists(DB_PATH):
        print(f"数据库文件不存在: {DB_PATH}，跳过迁移")
        return

    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()

    # 获取已有列
    cursor.execute("PRAGMA table_info(users)")
    user_cols = {c[1] for c in cursor.fetchall()}

    # 添加 User 表新字段
    if "department" not in user_cols:
        cursor.execute("ALTER TABLE users ADD COLUMN department VARCHAR(32) DEFAULT ''")
        print("+ users.department")
    if "leader_id" not in user_cols:
        cursor.execute("ALTER TABLE users ADD COLUMN leader_id INTEGER DEFAULT NULL")
        print("+ users.leader_id")

    # Candidate 表
    cursor.execute("PRAGMA table_info(candidates)")
    candidate_cols = {c[1] for c in cursor.fetchall()}

    if "creator_id" not in candidate_cols:
        cursor.execute("ALTER TABLE candidates ADD COLUMN creator_id INTEGER DEFAULT NULL")
        print("+ candidates.creator_id")

    # 更新已有 admin 用户的部门（如果存在）
    cursor.execute("UPDATE users SET department='管理', role='superadmin' WHERE username='admin' AND department=''")
    print("~ admin user updated")

    conn.commit()
    conn.close()
    print("迁移完成!")


if __name__ == "__main__":
    migrate()
