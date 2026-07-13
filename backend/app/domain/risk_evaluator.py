from dataclasses import dataclass
from datetime import date
from decimal import Decimal


@dataclass(frozen=True)
class RiskEvaluation:
    risk_level: str
    first_risk_date: date | None
    reason: str


def evaluate_risk(minimum_balance: Decimal, minimum_date: date, safety_balance: Decimal) -> RiskEvaluation:
    if minimum_balance < Decimal("0"):
        return RiskEvaluation("deficit", minimum_date, "未来余额将低于 0")
    if minimum_balance < safety_balance:
        return RiskEvaluation("buffer_warning", minimum_date, "未来最低余额将低于安全余额")
    return RiskEvaluation("safe", None, "未来最低余额高于安全余额")

