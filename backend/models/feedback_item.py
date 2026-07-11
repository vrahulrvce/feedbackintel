import uuid
from datetime import datetime

import sqlalchemy
from sqlalchemy import Boolean, DateTime, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from database import Base

# Valid sources to standardize ingestion
SOURCES = {"app_store", "play_store", "g2", "capterra", "nps", "support", "twitter", "in_app", "amazon"}


class FeedbackItem(Base):
    __tablename__ = "feedback_items"

    id: Mapped[str] = mapped_column(String, primary_key=True, default=lambda: str(uuid.uuid4()))

    source: Mapped[str] = mapped_column(String(50), nullable=False)  # one of SOURCES
    content: Mapped[str] = mapped_column(Text, nullable=False)
    rating: Mapped[int | None] = mapped_column(Integer)               # 1-5 stars or NPS 0-10
    category: Mapped[str | None] = mapped_column(String(100))         # "checkout" | "onboarding" | etc.
    author: Mapped[str | None] = mapped_column(String(255))
    source_date: Mapped[datetime | None] = mapped_column(DateTime)    # when review was written

    vector_bytes: Mapped[bytes | None] = mapped_column(sqlalchemy.LargeBinary, nullable=True)
    embedded: Mapped[bool] = mapped_column(Boolean, default=False)    # indexed in FAISS yet?
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
