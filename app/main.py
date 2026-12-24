from fastapi import FastAPI

from app.api.assets import router as assets_router
from app.core.exceptions import register_exception_handlers

app = FastAPI(
    title="SecureTrack API",
    description="Enterprise vulnerability and risk management platform",
    version="0.1.0",
    debug=False,
)

register_exception_handlers(app)

app.include_router(assets_router)


@app.get("/")
def root() -> dict[str, str]:
    return {
        "application": "SecureTrack",
        "version": "0.1.0",
        "description": "Vulnerability and risk management platform",
    }


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "healthy"}
