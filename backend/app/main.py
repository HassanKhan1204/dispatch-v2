from fastapi import FastAPI, Depends, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from sqlalchemy.orm import Session
from sqlalchemy import desc

from app.database import Base, engine, get_db
from app.models import Ticket
from app.tasks import classify_ticket

Base.metadata.create_all(bind=engine)

app = FastAPI(title="Dispatch API")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # dev only — lock this down for a real deployment
    allow_methods=["*"],
    allow_headers=["*"],
)


class TicketCreate(BaseModel):
    text: str


@app.post("/tickets")
def create_ticket(payload: TicketCreate, db: Session = Depends(get_db)):
    if not payload.text.strip():
        raise HTTPException(status_code=400, detail="Ticket text cannot be empty")

    ticket = Ticket(text=payload.text)
    db.add(ticket)
    db.commit()
    db.refresh(ticket)

    classify_ticket.delay(str(ticket.id))

    return ticket.to_dict()


@app.get("/tickets")
def list_tickets(db: Session = Depends(get_db)):
    tickets = db.query(Ticket).order_by(desc(Ticket.created_at)).all()
    return [t.to_dict() for t in tickets]


@app.get("/tickets/{ticket_id}")
def get_ticket(ticket_id: str, db: Session = Depends(get_db)):
    ticket = db.query(Ticket).filter(Ticket.id == ticket_id).first()
    if not ticket:
        raise HTTPException(status_code=404, detail="Ticket not found")
    return ticket.to_dict()


@app.get("/health")
def health():
    return {"status": "ok"}
