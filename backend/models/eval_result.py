import uuid
from datetime import datetime

from sqlalchemy import DateTime, Float, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from database import Base


class EvalResult(Base):
    __tablename__ = "eval_results"

    id: Mapped[str] = mapped_column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    insight_query_id: Mapped[str] = mapped_column(String, nullable=False, index=True)
    faithfulness: Mapped[float | None] = mapped_column(Float)     # report grounded in feedback?
    relevance: Mapped[float | None] = mapped_column(Float)        # report answers the question?
    specificity: Mapped[float | None] = mapped_column(Float)      # cites quotes vs generalizes?
    overall: Mapped[float | None] = mapped_column(Float)
    reasoning: Mapped[str | None] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
