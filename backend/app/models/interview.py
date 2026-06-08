import datetime
from sqlalchemy import String, Integer, Text, DateTime, ForeignKey, func
from sqlalchemy.orm import Mapped, mapped_column
from app.db.base import Base


class Interview(Base):
    __tablename__ = "interviews"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    candidate_id: Mapped[int] = mapped_column(Integer, ForeignKey("candidates.id"), nullable=False, index=True)
    round_type: Mapped[str] = mapped_column(String(32), default="")  # first / second / final
    round_name: Mapped[str] = mapped_column(String(32), default="")  # 初试 / 复试 / 终试
    interviewer: Mapped[str] = mapped_column(String(64), default="")
    interview_time: Mapped[datetime.datetime] = mapped_column(DateTime(timezone=True), nullable=True)
    transcript_text: Mapped[str] = mapped_column(Text, default="")
    transcript_jsonl: Mapped[str] = mapped_column(Text, default="")
    recommendation: Mapped[str] = mapped_column(String(64), default="")
    total_score: Mapped[int] = mapped_column(Integer, nullable=True)
    ai_result_json: Mapped[str] = mapped_column(Text, default="")
    ai_report_markdown: Mapped[str] = mapped_column(Text, default="")
    status: Mapped[str] = mapped_column(String(32), default="pending")  # pending / completed
    created_at: Mapped[datetime.datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime.datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())
