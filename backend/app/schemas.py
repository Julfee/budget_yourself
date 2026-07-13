import uuid
from datetime import date, datetime
from decimal import Decimal
from typing import Any

from pydantic import BaseModel, ConfigDict, Field

from app.domain.money import money_str


class ApiModel(BaseModel):
    model_config = ConfigDict(from_attributes=True, populate_by_name=True)


class AccountBase(ApiModel):
    name: str
    account_type: str = "bank_card"
    current_balance: Decimal = Decimal("0.00")
    include_in_forecast: bool = True
    sort_order: int = 0
    is_active: bool = True


class AccountCreate(AccountBase):
    pass


class AccountUpdate(ApiModel):
    name: str | None = None
    account_type: str | None = None
    current_balance: Decimal | None = None
    include_in_forecast: bool | None = None
    sort_order: int | None = None
    is_active: bool | None = None


class AccountRead(AccountBase):
    id: uuid.UUID
    created_at: datetime
    updated_at: datetime


class CashflowEventBase(ApiModel):
    name: str
    flow_type: str = Field(pattern="^(income|expense)$")
    amount: Decimal
    event_date: date
    account_id: uuid.UUID | None = None
    category_id: uuid.UUID | None = None
    status: str = "planned"
    certainty: str = "confirmed"
    note: str | None = None


class CashflowEventCreate(CashflowEventBase):
    pass


class CashflowEventUpdate(ApiModel):
    name: str | None = None
    flow_type: str | None = Field(default=None, pattern="^(income|expense)$")
    amount: Decimal | None = None
    event_date: date | None = None
    account_id: uuid.UUID | None = None
    category_id: uuid.UUID | None = None
    status: str | None = None
    certainty: str | None = None
    note: str | None = None


class CashflowEventRead(CashflowEventBase):
    id: uuid.UUID
    rule_id: uuid.UUID | None = None
    created_at: datetime
    updated_at: datetime


class CashflowRuleBase(ApiModel):
    name: str
    flow_type: str = Field(pattern="^(income|expense)$")
    amount: Decimal
    account_id: uuid.UUID | None = None
    category_id: uuid.UUID | None = None
    start_date: date
    end_date: date | None = None
    recurrence_type: str = Field(pattern="^(daily|weekly|monthly)$")
    recurrence_config: dict[str, Any] = Field(default_factory=dict)
    certainty: str = "confirmed"
    is_active: bool = True
    note: str | None = None


class CashflowRuleCreate(CashflowRuleBase):
    pass


class CashflowRuleUpdate(ApiModel):
    name: str | None = None
    flow_type: str | None = Field(default=None, pattern="^(income|expense)$")
    amount: Decimal | None = None
    account_id: uuid.UUID | None = None
    category_id: uuid.UUID | None = None
    start_date: date | None = None
    end_date: date | None = None
    recurrence_type: str | None = Field(default=None, pattern="^(daily|weekly|monthly)$")
    recurrence_config: dict[str, Any] | None = None
    certainty: str | None = None
    is_active: bool | None = None
    note: str | None = None


class CashflowRuleRead(CashflowRuleBase):
    id: uuid.UUID
    created_at: datetime
    updated_at: datetime


class BudgetSettingsRead(ApiModel):
    id: uuid.UUID
    payday: int
    salary_amount: Decimal
    forecast_days: int
    safety_balance: Decimal
    cycle_saving_target: Decimal
    cycle_variable_budget: Decimal
    timezone: str
    updated_at: datetime


class BudgetSettingsUpdate(ApiModel):
    payday: int | None = Field(default=None, ge=1, le=31)
    salary_amount: Decimal | None = None
    forecast_days: int | None = Field(default=None, ge=1, le=365)
    safety_balance: Decimal | None = None
    cycle_saving_target: Decimal | None = None
    cycle_variable_budget: Decimal | None = None
    timezone: str | None = None


class DailyEventRead(ApiModel):
    name: str
    flow_type: str
    amount: str
    certainty: str
    status: str


class DailyBalanceRead(ApiModel):
    date: date
    income: str
    expense: str
    variable_expense: str
    ending_balance: str
    events: list[DailyEventRead]


class ForecastSummary(ApiModel):
    current_balance: str
    next_payday: date
    days_until_payday: int
    disposable_amount: str
    suggested_daily_amount: str
    minimum_balance: str
    minimum_balance_date: date
    risk_level: str
    first_risk_date: date | None
    risk_reason: str


class ForecastExplanationRead(ApiModel):
    opening_balance: str
    income_before_payday: str
    fixed_expenses_before_payday: str
    remaining_variable_budget: str
    safety_balance: str
    saving_target: str
    raw_disposable_amount: str


class ForecastRead(ApiModel):
    summary: ForecastSummary
    timeline: list[DailyBalanceRead]
    explanation: ForecastExplanationRead


class SimulationEventCreate(ApiModel):
    name: str
    flow_type: str = Field(default="expense", pattern="^(income|expense)$")
    amount: Decimal
    event_date: date
    certainty: str = "confirmed"


class SimulationRequest(ApiModel):
    scenario_name: str = "模拟方案"
    events: list[SimulationEventCreate]


class SimulationDifference(ApiModel):
    disposable_amount_delta: str
    minimum_balance_delta: str
    risk_level_changed: bool


class SimulationRead(ApiModel):
    scenario_name: str
    baseline: ForecastRead
    simulated: ForecastRead
    difference: SimulationDifference


class BalanceSnapshotCreate(ApiModel):
    account_id: uuid.UUID
    snapshot_date: date | None = None
    actual_balance: Decimal
    predicted_balance: Decimal | None = None
    note: str | None = None


class BalanceSnapshotRead(ApiModel):
    id: uuid.UUID
    account_id: uuid.UUID
    snapshot_date: date
    actual_balance: Decimal
    predicted_balance: Decimal
    difference: Decimal
    note: str | None
    created_at: datetime


def forecast_to_schema(result) -> ForecastRead:
    return ForecastRead(
        summary=ForecastSummary(
            current_balance=money_str(result.current_balance),
            next_payday=result.next_payday,
            days_until_payday=result.days_until_payday,
            disposable_amount=money_str(result.disposable_amount),
            suggested_daily_amount=money_str(result.suggested_daily_amount),
            minimum_balance=money_str(result.minimum_balance),
            minimum_balance_date=result.minimum_balance_date,
            risk_level=result.risk_level,
            first_risk_date=result.first_risk_date,
            risk_reason=result.risk_reason,
        ),
        timeline=[
            DailyBalanceRead(
                date=row.date,
                income=money_str(row.income),
                expense=money_str(row.expense),
                variable_expense=money_str(row.variable_expense),
                ending_balance=money_str(row.ending_balance),
                events=[
                    DailyEventRead(
                        name=event.name,
                        flow_type=event.flow_type,
                        amount=money_str(event.amount),
                        certainty=event.certainty,
                        status=event.status,
                    )
                    for event in row.events
                ],
            )
            for row in result.timeline
        ],
        explanation=ForecastExplanationRead(
            opening_balance=money_str(result.explanation.opening_balance),
            income_before_payday=money_str(result.explanation.income_before_payday),
            fixed_expenses_before_payday=money_str(result.explanation.fixed_expenses_before_payday),
            remaining_variable_budget=money_str(result.explanation.remaining_variable_budget),
            safety_balance=money_str(result.explanation.safety_balance),
            saving_target=money_str(result.explanation.saving_target),
            raw_disposable_amount=money_str(result.explanation.raw_disposable_amount),
        ),
    )

