import uuid
from datetime import datetime, timezone

from sqlalchemy import Column, String, Integer, Boolean, DateTime, Text
from sqlalchemy.dialects.postgresql import UUID

from app.database import Base


class Ticket(Base):
    __tablename__ = "tickets"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    text = Column(Text, nullable=False)
    status = Column(String, default="pending")  # pending | done | failed

    category = Column(String, nullable=True)
    urgency = Column(String, nullable=True)  # critical | medium | low
    confidence = Column(Integer, nullable=True)
    draft_response = Column(Text, nullable=True)
    reasoning = Column(Text, nullable=True)
    escalate = Column(Boolean, default=False)
    error = Column(Text, nullable=True)

    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))

    def to_dict(self):
        return {
            "id": str(self.id),
            "text": self.text,
            "status": self.status,
            "category": self.category,
            "urgency": self.urgency,
            "confidence": self.confidence,
            "draft_response": self.draft_response,
            "reasoning": self.reasoning,
            "escalate": self.escalate,
            "error": self.error,
            "created_at": self.created_at.isoformat() if self.created_at else None,
        }
