import os
import json

import anthropic

from app.celery_app import celery_app
from app.database import SessionLocal
from app.models import Ticket

SYSTEM_PROMPT = (
    "You are a support ticket triage engine. Given a raw support ticket, respond "
    "with ONLY valid JSON, no preamble, no markdown fences, matching exactly this "
    'shape: {"category": string (one of: Bug, Billing, Account/Access, Feature '
    'Request, Security, General), "urgency": string (one of: critical, medium, '
    'low), "confidence": number (0-100), "draft_response": string (2-3 sentence '
    'friendly first response), "reasoning": string (one short sentence)}'
)

client = anthropic.Anthropic(api_key=os.environ.get("ANTHROPIC_API_KEY"))


@celery_app.task(name="app.tasks.classify_ticket")
def classify_ticket(ticket_id: str):
    db = SessionLocal()
    try:
        ticket = db.query(Ticket).filter(Ticket.id == ticket_id).first()
        if not ticket:
            return

        response = client.messages.create(
            model="claude-sonnet-4-6",
            max_tokens=1000,
            system=SYSTEM_PROMPT,
            messages=[{"role": "user", "content": f"Classify this ticket:\n\n{ticket.text}"}],
        )
        raw = "".join(block.text for block in response.content if hasattr(block, "text"))
        cleaned = raw.replace("```json", "").replace("```", "").strip()
        parsed = json.loads(cleaned)

        ticket.category = parsed.get("category")
        ticket.urgency = (parsed.get("urgency") or "medium").lower()
        ticket.confidence = parsed.get("confidence")
        ticket.draft_response = parsed.get("draft_response")
        ticket.reasoning = parsed.get("reasoning")
        ticket.escalate = (parsed.get("confidence") or 0) < 60
        ticket.status = "done"
    except Exception as e:
        ticket = db.query(Ticket).filter(Ticket.id == ticket_id).first()
        if ticket:
            ticket.status = "failed"
            ticket.error = str(e)
    finally:
        db.commit()
        db.close()
