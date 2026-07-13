from datetime import date

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.models import Account, BalanceSnapshot
from app.schemas import BalanceSnapshotCreate, BalanceSnapshotRead
from app.services import build_forecast

router = APIRouter()


@router.get("", response_model=list[BalanceSnapshotRead])
def list_snapshots(db: Session = Depends(get_db)):
    return db.scalars(select(BalanceSnapshot).order_by(BalanceSnapshot.snapshot_date.desc())).all()


@router.post("", response_model=BalanceSnapshotRead)
def create_snapshot(payload: BalanceSnapshotCreate, db: Session = Depends(get_db)):
    account = db.get(Account, payload.account_id)
    if account is None:
        raise HTTPException(status_code=404, detail="Account not found")

    snapshot_date = payload.snapshot_date or date.today()
    predicted = payload.predicted_balance
    if predicted is None:
        predicted = build_forecast(db, snapshot_date, days=1).current_balance

    snapshot = BalanceSnapshot(
        account_id=payload.account_id,
        snapshot_date=snapshot_date,
        actual_balance=payload.actual_balance,
        predicted_balance=predicted,
        difference=payload.actual_balance - predicted,
        note=payload.note,
    )
    account.current_balance = payload.actual_balance
    db.add(snapshot)
    db.commit()
    db.refresh(snapshot)
    return snapshot

