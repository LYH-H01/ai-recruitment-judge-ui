import datetime
from sqlalchemy import String, Integer, DateTime, func
from sqlalchemy.orm import Mapped, mapped_column
from app.db.base import Base


class Candidate(Base):
    __tablename__ = "candidates"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    name: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    phone: Mapped[str] = mapped_column(String(32), default="", index=True)
    email: Mapped[str] = mapped_column(String(128), default="")
    gender: Mapped[str] = mapped_column(String(8), default="")
    age: Mapped[int] = mapped_column(Integer, nullable=True)
    city: Mapped[str] = mapped_column(String(64), default="")
    current_company: Mapped[str] = mapped_column(String(128), default="")
    target_position: Mapped[str] = mapped_column(String(128), default="")
    position_type: Mapped[str] = mapped_column(String(32), default="", index=True)  # sales / delivery / development
    source: Mapped[str] = mapped_column(String(64), default="")
    status: Mapped[str] = mapped_column(String(32), default="new", index=True)
    # status flow: new -> resume_uploaded -> resume_screened -> interview_first -> interview_second -> interview_final -> offer -> hired -> rejected
    created_at: Mapped[datetime.datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime.datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())
