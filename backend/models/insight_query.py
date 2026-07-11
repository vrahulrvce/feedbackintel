import uuid
from datetime import datetime

from sqlalchemy import DateTime, Float, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from database import Base


class InsightQuery(Base):
    __tablename__ = "insight_queries"

    id: Mapped[str] = mapped_column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    question: Mapped[str] = mapped_column(Text, nullable=False)
    report: Mapped[str | None] = mapped_column(Text)             # the full generated insight report
    themes_json: Mapped[str | None] = mapped_column(Text)        # planner's sub-themes as JSON list
    cited_ids_json: Mapped[str | None] = mapped_column(Text)     # feedback_item IDs used in report
    contexts_json: Mapped[str | None] = mapped_column(Text)      # raw retrieved feedback (for eval)
    latency_ms: Mapped[float | None] = mapped_column(Float)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
