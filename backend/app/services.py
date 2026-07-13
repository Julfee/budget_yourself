from datetime import date, timedelta
from decimal import Decimal

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.domain.forecast_engine import ForecastEvent, ForecastInput, forecast
from app.domain.recurrence_engine import expand_rule
from app.models import Account, BudgetSettings, CashflowEvent, CashflowRule


def get_settings_row(db: Session) -> BudgetSettings:
    settings = db.scalar(select(BudgetSettings).limit(1))
    if settings is None:
        settings = BudgetSettings()
        db.add(settings)
        db.commit()
        db.refresh(settings)
    return settings


def opening_balance(db: Session) -> Decimal:
    accounts = db.scalars(
        select(Account).where(Account.is_active.is_(True), Account.include_in_forecast.is_(True))
    ).all()
    return sum((account.current_balance for account in accounts), Decimal("0.00"))


def collect_forecast_events(db: Session, start: date, days: int, settings: BudgetSettings) -> list[ForecastEvent]:
    end = start + timedelta(days=days - 1)
    events: list[ForecastEvent] = []

    stored_events = db.scalars(
        select(CashflowEvent)
        .where(CashflowEvent.event_date >= start, CashflowEvent.event_date <= end)
        .where(CashflowEvent.status != "cancelled")
    ).all()
    for event in stored_events:
        events.append(
            ForecastEvent(
                name=event.name,
                flow_type=event.flow_type,
                amount=event.amount,
                event_date=event.event_date,
                certainty=event.certainty,
                status=event.status,
            )
        )

    rules = db.scalars(select(CashflowRule).where(CashflowRule.is_active.is_(True))).all()
    for rule in rules:
        events.extend(
            expand_rule(
                name=rule.name,
                flow_type=rule.flow_type,
                amount=rule.amount,
                start_date=rule.start_date,
                end_date=rule.end_date,
                recurrence_type=rule.recurrence_type,
                recurrence_config=rule.recurrence_config or {},
                certainty=rule.certainty,
                range_start=start,
                range_end=end,
            )
        )

    return events


def build_forecast(db: Session, start: date, days: int | None = None, extra_events: list[ForecastEvent] | None = None):
    settings = get_settings_row(db)
    horizon = days or settings.forecast_days
    events = collect_forecast_events(db, start, horizon, settings)
    if extra_events:
        events.extend(extra_events)
    return forecast(
        ForecastInput(
            start_date=start,
            opening_balance=opening_balance(db),
            events=events,
            # 单页日历只预测用户明确记录的收支，不再隐式摊销日常预算。
            variable_budget=Decimal("0.00"),
            safety_balance=Decimal("0.00"),
            payday=settings.payday,
            forecast_days=horizon,
            saving_target=Decimal("0.00"),
        )
    )
