import calendar
from datetime import date, timedelta
from decimal import Decimal

from app.domain.forecast_engine import ForecastEvent


def _month_distance(start: date, current: date) -> int:
    return (current.year - start.year) * 12 + current.month - start.month


def _monthly_occurrence(year: int, month: int, day: int, strategy: str) -> date | None:
    last_day = calendar.monthrange(year, month)[1]
    if day <= last_day:
        return date(year, month, day)
    if strategy == "skip":
        return None
    return date(year, month, last_day)


def expand_rule(
    *,
    name: str,
    flow_type: str,
    amount: Decimal,
    start_date: date,
    end_date: date | None,
    recurrence_type: str,
    recurrence_config: dict,
    certainty: str,
    range_start: date,
    range_end: date,
) -> list[ForecastEvent]:
    effective_start = max(start_date, range_start)
    effective_end = min(end_date or range_end, range_end)
    if effective_start > effective_end:
        return []

    events: list[ForecastEvent] = []

    if recurrence_type == "daily":
        interval = int(recurrence_config.get("interval", 1))
        current = start_date
        while current < effective_start:
            current += timedelta(days=interval)
        while current <= effective_end:
            events.append(ForecastEvent(name, flow_type, amount, current, certainty=certainty))
            current += timedelta(days=interval)

    elif recurrence_type == "weekly":
        interval = int(recurrence_config.get("interval", 1))
        weekdays = set(int(day) for day in recurrence_config.get("weekdays", [start_date.weekday()]))
        current = effective_start
        while current <= effective_end:
            week_distance = (current - start_date).days // 7
            if week_distance >= 0 and week_distance % interval == 0 and current.weekday() in weekdays:
                events.append(ForecastEvent(name, flow_type, amount, current, certainty=certainty))
            current += timedelta(days=1)

    elif recurrence_type == "monthly":
        interval = int(recurrence_config.get("interval", 1))
        day = int(recurrence_config.get("day_of_month", start_date.day))
        strategy = recurrence_config.get("month_end_strategy", "last_day")
        cursor = date(effective_start.year, effective_start.month, 1)
        while cursor <= effective_end:
            distance = _month_distance(start_date, cursor)
            if distance >= 0 and distance % interval == 0:
                occurrence = _monthly_occurrence(cursor.year, cursor.month, day, strategy)
                if occurrence and effective_start <= occurrence <= effective_end and occurrence >= start_date:
                    events.append(ForecastEvent(name, flow_type, amount, occurrence, certainty=certainty))
            if cursor.month == 12:
                cursor = date(cursor.year + 1, 1, 1)
            else:
                cursor = date(cursor.year, cursor.month + 1, 1)

    return events

