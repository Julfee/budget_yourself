from datetime import date
from decimal import Decimal

from app.domain.forecast_engine import ForecastEvent, ForecastInput, forecast
from app.domain.recurrence_engine import expand_rule


def test_forecast_uses_decimal_money_and_finds_minimum():
    result = forecast(
        ForecastInput(
            start_date=date(2026, 7, 13),
            opening_balance=Decimal("1000.00"),
            events=[
                ForecastEvent("工资", "income", Decimal("3000.00"), date(2026, 7, 15)),
                ForecastEvent("房租", "expense", Decimal("1500.00"), date(2026, 7, 16)),
            ],
            variable_budget=Decimal("0.30"),
            safety_balance=Decimal("500.00"),
            payday=15,
            forecast_days=5,
        )
    )

    assert result.timeline[0].variable_expense == Decimal("0.01")
    assert result.minimum_balance == Decimal("999.98")
    assert result.minimum_balance_date == date(2026, 7, 14)
    assert result.risk_level == "safe"


def test_disposable_amount_is_clamped_but_raw_gap_is_visible():
    result = forecast(
        ForecastInput(
            start_date=date(2026, 7, 13),
            opening_balance=Decimal("1000.00"),
            events=[ForecastEvent("账单", "expense", Decimal("900.00"), date(2026, 7, 14))],
            variable_budget=Decimal("0.00"),
            safety_balance=Decimal("500.00"),
            payday=15,
            forecast_days=3,
        )
    )

    assert result.disposable_amount == Decimal("0.00")
    assert result.explanation.raw_disposable_amount == Decimal("-400.00")


def test_monthly_recurrence_clamps_month_end():
    events = expand_rule(
        name="房租",
        flow_type="expense",
        amount=Decimal("2000.00"),
        start_date=date(2026, 1, 31),
        end_date=None,
        recurrence_type="monthly",
        recurrence_config={"day_of_month": 31, "month_end_strategy": "last_day"},
        certainty="confirmed",
        range_start=date(2026, 2, 1),
        range_end=date(2026, 3, 31),
    )

    assert [event.event_date for event in events] == [date(2026, 2, 28), date(2026, 3, 31)]
