from datetime import date
from decimal import Decimal

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.domain.forecast_engine import ForecastEvent
from app.domain.money import money_str
from app.schemas import ForecastRead, SimulationDifference, SimulationRead, SimulationRequest, forecast_to_schema
from app.services import build_forecast

router = APIRouter()


@router.get("", response_model=ForecastRead)
def get_forecast(
    start_date: date = Query(default_factory=date.today),
    days: int | None = Query(default=None, ge=1, le=365),
    db: Session = Depends(get_db),
):
    return forecast_to_schema(build_forecast(db, start_date, days))


@router.post("/simulate", response_model=SimulationRead)
def simulate(payload: SimulationRequest, db: Session = Depends(get_db)):
    today = date.today()
    baseline = build_forecast(db, today)
    extra_events = [
        ForecastEvent(
            name=event.name,
            flow_type=event.flow_type,
            amount=event.amount,
            event_date=event.event_date,
            certainty=event.certainty,
            status="simulation",
        )
        for event in payload.events
    ]
    simulated = build_forecast(db, today, extra_events=extra_events)
    return SimulationRead(
        scenario_name=payload.scenario_name,
        baseline=forecast_to_schema(baseline),
        simulated=forecast_to_schema(simulated),
        difference=SimulationDifference(
            disposable_amount_delta=money_str(simulated.disposable_amount - baseline.disposable_amount),
            minimum_balance_delta=money_str(simulated.minimum_balance - baseline.minimum_balance),
            risk_level_changed=simulated.risk_level != baseline.risk_level,
        ),
    )

