from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.schemas import BudgetSettingsRead, BudgetSettingsUpdate
from app.services import get_settings_row

router = APIRouter()


@router.get("", response_model=BudgetSettingsRead)
def read_settings(db: Session = Depends(get_db)):
    return get_settings_row(db)


@router.patch("", response_model=BudgetSettingsRead)
def update_settings(payload: BudgetSettingsUpdate, db: Session = Depends(get_db)):
    settings = get_settings_row(db)
    for key, value in payload.model_dump(exclude_unset=True).items():
        setattr(settings, key, value)
    db.commit()
    db.refresh(settings)
    return settings

