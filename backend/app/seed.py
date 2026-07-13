from decimal import Decimal

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import Account, BudgetSettings, Category


DEFAULT_CATEGORIES = [
    ("工资", "income", "salary"),
    ("其他收入", "income", "income"),
    ("餐饮", "expense", "food"),
    ("交通", "expense", "transport"),
    ("住房", "expense", "home"),
    ("购物", "expense", "shopping"),
    ("娱乐", "expense", "entertainment"),
    ("其他支出", "expense", "expense"),
]


def ensure_seed_data(db: Session) -> None:
    if db.scalar(select(BudgetSettings).limit(1)) is None:
        db.add(BudgetSettings())

    if db.scalar(select(Account).limit(1)) is None:
        db.add(Account(name="默认账户", account_type="bank_card", current_balance=Decimal("0.00")))

    if db.scalar(select(Category).limit(1)) is None:
        for index, (name, flow_type, icon) in enumerate(DEFAULT_CATEGORIES):
            db.add(Category(name=name, flow_type=flow_type, icon=icon, sort_order=index))

    db.commit()

