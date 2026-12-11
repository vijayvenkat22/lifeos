from fastapi import FastAPI

from app.api.health import router as health_router
from app.core.config import Settings, get_settings


def create_app(settings: Settings | None = None) -> FastAPI:
    settings = settings or get_settings()
    app = FastAPI(
        title=settings.app_name,
        # API docs list every endpoint; expose them only on a developer machine
        openapi_url="/openapi.json" if settings.app_env == "local" else None,
    )
    app.include_router(health_router)
    return app


app = create_app()