"""
导入测试候选人「刘利松」的完整数据（候选人 + 简历分析 + 2轮面试评估）。
运行方式:
  cd backend
  source .venv/Scripts/activate && python seed_candidate_lsl.py
"""
import os, sys, json

# 解决 Windows 终端 GBK 编码无法打印 emoji 的问题
if sys.stdout.encoding and sys.stdout.encoding.upper() in ("GBK", "GB2312", "CP936"):
    sys.stdout.reconfigure(encoding="utf-8")

os.chdir(os.path.dirname(os.path.abspath(__file__)))

# ── 读 markdown 报告 ──
BASE = os.path.join("..", "test", "person", "刘利松")

def read_md(filename):
    path = os.path.join(BASE, filename)
    if os.path.exists(path):
        with open(path, "r", encoding="utf-8") as f:
            return f.read()
    print(f"  ⚠️ 文件不存在: {path}")
    return ""

resume_report   = read_md("简历分析报告_20260519.md")
interview1_report = read_md("面试第1轮_分析报告.md")
interview2_report = read_md("面试第2轮_分析报告.md")

# ── DB 连接 ──
from sqlalchemy import create_engine, text as sql_text
from app.core.config import settings

engine = create_engine(settings.database_url, pool_pre_ping=True)
print(f"连接数据库: {settings.database_url}")

with engine.connect() as conn:
    # 检查是否已存在
    row = conn.execute(
        sql_text("SELECT id FROM candidates WHERE name = '刘利松'")
    ).fetchone()
    if row:
        print(f"⚠️ 候选人「刘利松」已存在 (id={row[0]})，跳过导入")
        exit(0)

    # ── 1. 创建候选人 ──
    r = conn.execute(
        sql_text("""
            INSERT INTO candidates (name, phone, age, city, current_company,
                                    target_position, position_type, status)
            VALUES (:name, :phone, :age, :city, :company,
                    :position, :ptype, :status)
            RETURNING id
        """),
        {
            "name": "刘利松", "phone": "13800000000", "age": 28,
            "city": "天津", "company": "华为技术有限公司",
            "position": "交通行业线销售", "ptype": "sales",
            "status": "interview_final",
        }
    )
    candidate_id = r.scalar()
    print(f"[OK] 创建候选人: id={candidate_id}")

    # ── 2. 创建简历 ──
    r = conn.execute(
        sql_text("""
            INSERT INTO resumes (candidate_id, position_type, classification, recommendation,
                                 total_score, ai_result_json, ai_report_markdown, skill_name)
            VALUES (:cid, :ptype, :clf, :rec, :score, :json, :md, :skill)
            RETURNING id
        """),
        {
            "cid": candidate_id, "ptype": "sales",
            "clf": "白名单", "rec": "通过 — 白名单，建议进入面试环节",
            "score": 81,
            "json": json.dumps({
                "定位": "高能基础信息类", "综合等级": "白名单", "是否通过": "通过"
            }, ensure_ascii=False),
            "md": resume_report,
            "skill": "X2",
        }
    )
    resume_id = r.scalar()
    print(f"✅ 创建简历: id={resume_id}")

    # ── 3. 简历评估版本 ──
    conn.execute(
        sql_text("""
            INSERT INTO evaluation_versions
                (candidate_id, target_type, target_id, version_no, source,
                 result_json, report_markdown)
            VALUES (:cid, :ttype, :tid, 1, 'ai', :json, :md)
        """),
        {
            "cid": candidate_id, "ttype": "resume", "tid": resume_id,
            "json": json.dumps({"classification": "白名单", "recommendation": "通过", "total_score": 81}, ensure_ascii=False),
            "md": resume_report,
        }
    )

    # ── 4. 面试第1轮（初试） ──
    r = conn.execute(
        sql_text("""
            INSERT INTO interviews (candidate_id, round_type, round_name, interviewer,
                                    recommendation, total_score, ai_report_markdown, status)
            VALUES (:cid, :rtype, :rname, :ivwer, :rec, :score, :md, 'completed')
            RETURNING id
        """),
        {
            "cid": candidate_id, "rtype": "first", "rname": "初试",
            "ivwer": "AI面试官",
            "rec": "优先录用", "score": 81,
            "md": interview1_report,
        }
    )
    i1_id = r.scalar()
    print(f"✅ 创建面试第1轮: id={i1_id}")

    # ── 5. 面试第1轮评估版本 ──
    conn.execute(
        sql_text("""
            INSERT INTO evaluation_versions
                (candidate_id, target_type, target_id, version_no, source,
                 result_json, report_markdown)
            VALUES (:cid, :ttype, :tid, 1, 'ai', :json, :md)
        """),
        {
            "cid": candidate_id, "ttype": "interview", "tid": i1_id,
            "json": json.dumps({
                "round": "first", "round_name": "初试",
                "total_score": 81.28, "grade": "A+", "recommendation": "优先录用"
            }, ensure_ascii=False),
            "md": interview1_report,
        }
    )

    # ── 6. 面试第2轮（终试） ──
    r = conn.execute(
        sql_text("""
            INSERT INTO interviews (candidate_id, round_type, round_name, interviewer,
                                    recommendation, total_score, ai_report_markdown, status)
            VALUES (:cid, :rtype, :rname, :ivwer, :rec, :score, :md, 'completed')
            RETURNING id
        """),
        {
            "cid": candidate_id, "rtype": "final", "rname": "终试",
            "ivwer": "肖枫",
            "rec": "优先录用", "score": 81,
            "md": interview2_report,
        }
    )
    i2_id = r.scalar()
    print(f"✅ 创建面试第2轮: id={i2_id}")

    # ── 7. 面试第2轮评估版本 ──
    conn.execute(
        sql_text("""
            INSERT INTO evaluation_versions
                (candidate_id, target_type, target_id, version_no, source,
                 result_json, report_markdown)
            VALUES (:cid, :ttype, :tid, 1, 'ai', :json, :md)
        """),
        {
            "cid": candidate_id, "ttype": "interview", "tid": i2_id,
            "json": json.dumps({
                "round": "final", "round_name": "终试",
                "total_score": 81.06, "grade": "A+", "recommendation": "优先录用"
            }, ensure_ascii=False),
            "md": interview2_report,
        }
    )

    conn.commit()

print(f"\n🎉 导入完成！候选人「刘利松」完整数据已写入数据库。")
print(f"   - 候选人 ID: {candidate_id}")
print(f"   - 简历 ID: {resume_id}")
print(f"   - 面试第1轮 ID: {i1_id}")
print(f"   - 面试第2轮 ID: {i2_id}")
print(f"\n现在打开前端，刷新页面即可看到「刘利松」的数据。")
