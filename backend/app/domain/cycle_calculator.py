import calendar
from datetime import date


def clamp_day(year: int, month: int, day: int) -> int:
    return min(day, calendar.monthrange(year, month)[1])


def add_months(value: date, months: int) -> date:
    month_index = value.month - 1 + months
    year = value.year + month_index // 12
    month = month_index % 12 + 1
    return date(year, month, clamp_day(year, month, value.day))


def payday_for_month(year: int, month: int, payday: int) -> date:
    return date(year, month, clamp_day(year, month, payday))


def next_payday(current: date, payday: int) -> date:
    candidate = payday_for_month(current.year, current.month, payday)
    if current <= candidate:
        return candidate
    next_month = add_months(candidate, 1)
    return payday_for_month(next_month.year, next_month.month, payday)


def previous_payday(current: date, payday: int) -> date:
    candidate = payday_for_month(current.year, current.month, payday)
    if current >= candidate:
        return candidate
    prev_month = add_months(candidate, -1)
    return payday_for_month(prev_month.year, prev_month.month, payday)


def cycle_bounds(current: date, payday: int) -> tuple[date, date]:
    start = previous_payday(current, payday)
    end = add_months(start, 1)
    return start, end


def cycle_length(current: date, payday: int) -> int:
    start, end = cycle_bounds(current, payday)
    return max((end - start).days, 1)

