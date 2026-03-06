from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api import analysis as analysis_router
from app.api import auth as auth_router
from app.api import chat as chat_router
from app.api import report as report_router
from app.api import sessions as sessions_router
from app.core.config import get_settings
from app.db.session import Base, engine


def create_app() -> FastAPI:
    settings = get_settings()
    app = FastAPI(title=settings.APP_NAME)

    app.add_middleware(
        CORSMiddleware,
        allow_origins=["*"],
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    @app.on_event("startup")
    def on_startup() -> None:
        # Ensure database tables exist. For production, prefer Alembic migrations.
        Base.metadata.create_all(bind=engine)

    api_prefix = settings.API_V1_PREFIX
    app.include_router(auth_router.router, prefix=api_prefix)
    app.include_router(sessions_router.router, prefix=api_prefix)
    app.include_router(report_router.router, prefix=api_prefix)
    app.include_router(analysis_router.router, prefix=api_prefix)
    app.include_router(chat_router.router, prefix=api_prefix)

    return app


app = create_app()

