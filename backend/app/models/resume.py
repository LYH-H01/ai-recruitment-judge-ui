import datetime
from sqlalchemy import String, Integer, Text, DateTime, ForeignKey, func
from sqlalchemy.orm import Mapped, mapped_column
from app.db.base import Base


class Resume(Base):
    __tablename__ = "resumes"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    candidate_id: Mapped[int] = mapped_column(Integer, ForeignKey("candidates.id"), nullable=False, index=True)
    file_asset_id: Mapped[int] = mapped_column(Integer, ForeignKey("file_assets.id"), nullable=True)
    raw_text: Mapped[str] = mapped_column(Text, default="")
    position_type: Mapped[str] = mapped_column(String(32), default="")
    classification: Mapped[str] = mapped_column(String(32), default="")  # 黑名单 / 灰名单 / 白名单
    recommendation: Mapped[str] = mapped_column(String(64), default="")
    total_score: Mapped[int] = mapped_column(Integer, nullable=True)
    ai_result_json: Mapped[str] = mapped_column(Text, default="")  # JSON string
    ai_report_markdown: Mapped[str] = mapped_column(Text, default="")
    skill_name: Mapped[str] = mapped_column(String(64), default="")
    model_version: Mapped[str] = mapped_column(String(64), default="")
    created_at: Mapped[datetime.datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime.datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())
