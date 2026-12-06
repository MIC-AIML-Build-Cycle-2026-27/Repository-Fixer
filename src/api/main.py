from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from src.api import health, runs, webhook
from src.config import get_settings

settings = get_settings()

app = FastAPI(title=settings.app_name)

# The frontend runs on another origin, so browsers block its calls unless we allow it here.
# Only GET is allowed: the dashboard just reads. GitHub's webhook is not a browser call.
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origin_list,
    allow_methods=["GET"],
    allow_headers=["*"],
)

app.include_router(health.router)
app.include_router(webhook.router)
app.include_router(runs.router)


@app.get("/")
def root() -> dict:
    return {"service": settings.app_name, "docs": "/docs"}
