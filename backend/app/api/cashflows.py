import uuid

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.models import CashflowEvent, CashflowRule
from app.schemas import (
    CashflowEventCreate,
    CashflowEventRead,
    CashflowEventUpdate,
    CashflowRuleCreate,
    CashflowRuleRead,
    CashflowRuleUpdate,
)

router = APIRouter()


@router.get("/events", response_model=list[CashflowEventRead])
def list_events(db: Session = Depends(get_db)):
    return db.scalars(select(CashflowEvent).order_by(CashflowEvent.event_date, CashflowEvent.created_at)).all()


@router.post("/events", response_model=CashflowEventRead)
def create_event(payload: CashflowEventCreate, db: Session = Depends(get_db)):
    event = CashflowEvent(**payload.model_dump())
    db.add(event)
    db.commit()
    db.refresh(event)
    return event


@router.patch("/events/{event_id}", response_model=CashflowEventRead)
def update_event(event_id: uuid.UUID, payload: CashflowEventUpdate, db: Session = Depends(get_db)):
    event = db.get(CashflowEvent, event_id)
    if event is None:
        raise HTTPException(status_code=404, detail="Event not found")
    for key, value in payload.model_dump(exclude_unset=True).items():
        setattr(event, key, value)
    db.commit()
    db.refresh(event)
    return event


@router.delete("/events/{event_id}", status_code=204)
def delete_event(event_id: uuid.UUID, db: Session = Depends(get_db)):
    event = db.get(CashflowEvent, event_id)
    if event is None:
        raise HTTPException(status_code=404, detail="Event not found")
    event.status = "cancelled"
    db.commit()


@router.get("/rules", response_model=list[CashflowRuleRead])
def list_rules(db: Session = Depends(get_db)):
    return db.scalars(select(CashflowRule).order_by(CashflowRule.start_date, CashflowRule.created_at)).all()


@router.post("/rules", response_model=CashflowRuleRead)
def create_rule(payload: CashflowRuleCreate, db: Session = Depends(get_db)):
    rule = CashflowRule(**payload.model_dump())
    db.add(rule)
    db.commit()
    db.refresh(rule)
    return rule


@router.patch("/rules/{rule_id}", response_model=CashflowRuleRead)
def update_rule(rule_id: uuid.UUID, payload: CashflowRuleUpdate, db: Session = Depends(get_db)):
    rule = db.get(CashflowRule, rule_id)
    if rule is None:
        raise HTTPException(status_code=404, detail="Rule not found")
    for key, value in payload.model_dump(exclude_unset=True).items():
        setattr(rule, key, value)
    db.commit()
    db.refresh(rule)
    return rule


@router.delete("/rules/{rule_id}", status_code=204)
def delete_rule(rule_id: uuid.UUID, db: Session = Depends(get_db)):
    rule = db.get(CashflowRule, rule_id)
    if rule is None:
        raise HTTPException(status_code=404, detail="Rule not found")
    rule.is_active = False
    db.commit()

