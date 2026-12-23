from fastapi import FastAPI

from app.api.assets import router as assets_router

app = FastAPI(
    title="SecureTrack API",
    description="Enterprise vulnerability and risk management platform",
    version="0.1.0",
)

app.include_router(assets_router)


@app.get("/", tags=["System"])
def root():
    return {
        "application": "SecureTrack",
        "version": "0.1.0",
        "description": "Vulnerability and risk management platform",
    }


@app.get("/health", tags=["System"])
def health_check():
    return {"status": "healthy"}
