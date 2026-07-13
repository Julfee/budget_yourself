from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api import accounts, cashflows, forecasts, settings, snapshots
from app.core.config import get_settings
from app.core.database import Base, engine, SessionLocal
from app.seed import ensure_seed_data


config = get_settings()

app = FastAPI(title=config.app_name)

app.add_middleware(
    CORSMiddleware,
    allow_origins=config.cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.on_event("startup")
def startup() -> None:
    # Personal MVP convenience: tables are created automatically.
    # Alembic migration is also provided for stricter environments.
    Base.metadata.create_all(bind=engine)
    with SessionLocal() as db:
        ensure_seed_data(db)


@app.get("/api/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


app.include_router(accounts.router, prefix="/api/accounts", tags=["accounts"])
app.include_router(cashflows.router, prefix="/api/cashflows", tags=["cashflows"])
app.include_router(forecasts.router, prefix="/api/forecast", tags=["forecast"])
app.include_router(snapshots.router, prefix="/api/balance-snapshots", tags=["balance-snapshots"])
app.include_router(settings.router, prefix="/api/settings", tags=["settings"])

