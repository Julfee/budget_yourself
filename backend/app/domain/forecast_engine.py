from dataclasses import dataclass, field
from datetime import date, timedelta
from decimal import Decimal

from app.domain.cycle_calculator import cycle_length, next_payday
from app.domain.money import money
from app.domain.risk_evaluator import evaluate_risk


@dataclass(frozen=True)
class ForecastEvent:
    name: str
    flow_type: str
    amount: Decimal
    event_date: date
    certainty: str = "confirmed"
    status: str = "planned"


@dataclass(frozen=True)
class ForecastInput:
    start_date: date
    opening_balance: Decimal
    events: list[ForecastEvent]
    variable_budget: Decimal
    safety_balance: Decimal
    payday: int
    forecast_days: int = 90
    saving_target: Decimal = Decimal("0.00")


@dataclass(frozen=True)
class DailyEvent:
    name: str
    flow_type: str
    amount: Decimal
    certainty: str
    status: str


@dataclass(frozen=True)
class DailyBalance:
    date: date
    income: Decimal
    expense: Decimal
    variable_expense: Decimal
    ending_balance: Decimal
    events: list[DailyEvent] = field(default_factory=list)


@dataclass(frozen=True)
class ForecastExplanation:
    opening_balance: Decimal
    income_before_payday: Decimal
    fixed_expenses_before_payday: Decimal
    remaining_variable_budget: Decimal
    safety_balance: Decimal
    saving_target: Decimal
    raw_disposable_amount: Decimal


@dataclass(frozen=True)
class ForecastResult:
    timeline: list[DailyBalance]
    current_balance: Decimal
    next_payday: date
    days_until_payday: int
    minimum_balance: Decimal
    minimum_balance_date: date
    disposable_amount: Decimal
    suggested_daily_amount: Decimal
    risk_level: str
    first_risk_date: date | None
    risk_reason: str
    explanation: ForecastExplanation


def _daily_variable_amount(target_date: date, payday: int, variable_budget: Decimal) -> Decimal:
    if variable_budget <= 0:
        return Decimal("0.00")
    return money(variable_budget / Decimal(cycle_length(target_date, payday)))


def forecast(payload: ForecastInput) -> ForecastResult:
    if payload.forecast_days <= 0:
        raise ValueError("forecast_days must be positive")

    events_by_date: dict[date, list[ForecastEvent]] = {}
    end_date = payload.start_date + timedelta(days=payload.forecast_days - 1)
    for event in payload.events:
        if payload.start_date <= event.event_date <= end_date and event.status != "cancelled":
            events_by_date.setdefault(event.event_date, []).append(event)

    balance = money(payload.opening_balance)
    timeline: list[DailyBalance] = []

    for offset in range(payload.forecast_days):
        current_date = payload.start_date + timedelta(days=offset)
        day_events = events_by_date.get(current_date, [])
        income = money(sum((event.amount for event in day_events if event.flow_type == "income"), Decimal("0.00")))
        fixed_expense = money(
            sum((event.amount for event in day_events if event.flow_type == "expense"), Decimal("0.00"))
        )
        variable_expense = _daily_variable_amount(current_date, payload.payday, payload.variable_budget)
        balance = money(balance + income - fixed_expense - variable_expense)
        timeline.append(
            DailyBalance(
                date=current_date,
                income=income,
                expense=fixed_expense,
                variable_expense=variable_expense,
                ending_balance=balance,
                events=[
                    DailyEvent(event.name, event.flow_type, money(event.amount), event.certainty, event.status)
                    for event in day_events
                ],
            )
        )

    minimum_day = min(timeline, key=lambda row: row.ending_balance)
    payday_date = next_payday(payload.start_date, payload.payday)
    days_until_payday = max((payday_date - payload.start_date).days, 0)

    before_payday_events = [
        event
        for event in payload.events
        if payload.start_date <= event.event_date < payday_date and event.status != "cancelled"
    ]
    income_before_payday = money(
        sum((event.amount for event in before_payday_events if event.flow_type == "income"), Decimal("0.00"))
    )
    fixed_expenses_before_payday = money(
        sum((event.amount for event in before_payday_events if event.flow_type == "expense"), Decimal("0.00"))
    )
    remaining_variable_budget = money(
        sum(
            (
                _daily_variable_amount(payload.start_date + timedelta(days=offset), payload.payday, payload.variable_budget)
                for offset in range(days_until_payday)
            ),
            Decimal("0.00"),
        )
    )
    raw_disposable = money(
        payload.opening_balance
        + income_before_payday
        - fixed_expenses_before_payday
        - remaining_variable_budget
        - payload.safety_balance
        - payload.saving_target
    )
    disposable = max(raw_disposable, Decimal("0.00"))
    divisor = Decimal(max(days_until_payday, 1))
    suggested_daily = money(disposable / divisor)
    risk = evaluate_risk(minimum_day.ending_balance, minimum_day.date, payload.safety_balance)

    return ForecastResult(
        timeline=timeline,
        current_balance=money(payload.opening_balance),
        next_payday=payday_date,
        days_until_payday=days_until_payday,
        minimum_balance=minimum_day.ending_balance,
        minimum_balance_date=minimum_day.date,
        disposable_amount=money(disposable),
        suggested_daily_amount=suggested_daily,
        risk_level=risk.risk_level,
        first_risk_date=risk.first_risk_date,
        risk_reason=risk.reason,
        explanation=ForecastExplanation(
            opening_balance=money(payload.opening_balance),
            income_before_payday=income_before_payday,
            fixed_expenses_before_payday=fixed_expenses_before_payday,
            remaining_variable_budget=remaining_variable_budget,
            safety_balance=money(payload.safety_balance),
            saving_target=money(payload.saving_target),
            raw_disposable_amount=raw_disposable,
        ),
    )

