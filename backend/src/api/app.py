import logging
import os
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles
from pathlib import Path

from src.dependencies import get_config, get_progress_service, get_redis_service
from .error import ClientError, ServerError
from .rate_limit_middleware import RateLimitMiddleware
from .routes import auth, repo, users, github, chat, wiki, graph, notifications

logger = logging.getLogger(__name__)


async def handle_unexpected_error(request: Request, exc: Exception):
    return JSONResponse(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        content={"error": "Internal server error"},
    )


async def handle_client_error(request, exc: ClientError) -> JSONResponse:
    return JSONResponse(
        status_code=exc.get_status_code(),
        content={"error": exc.to_dict()},
    )


async def handle_server_error(request, exc: ServerError) -> JSONResponse:
    return JSONResponse(
        status_code=exc.get_status_code(),
        content={"error": exc.to_dict()},
    )


@asynccontextmanager
async def lifespan(app: FastAPI):
    logger.info("Starting up application...")

    # Fail-safe: Cleanup Zombie Tasks
    try:
        progress_svc = get_progress_service()
        # redis_svc is already injected
        count = await progress_svc.cleanup_zombies()
        if count > 0:
            logger.warning(
                f"Startup Recovery: Cleaned up {count} zombie ingestion tasks."
            )
    except Exception as e:
        logger.error(f"Startup Recovery logic failed: {e}")

    yield
    logger.info("Application shutdown complete")


def create_app() -> FastAPI:
    config = get_config()

    app = FastAPI(
        title="Code Intelligence Backend",
        version="0.1.0",
        lifespan=lifespan,
    )

    @app.get("/health", tags=["system"])
    async def health() -> dict[str, str]:
        return {"status": "ok"}

    app.add_middleware(RateLimitMiddleware)

    app.add_middleware(
        CORSMiddleware,
        allow_origins=config.api.cors_origins,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    app.include_router(auth.router, prefix=config.api.prefix, tags=["AUTH"])
    app.include_router(repo.router, prefix=config.api.prefix, tags=["REPOS"])
    app.include_router(users.router, prefix=config.api.prefix, tags=["USERS"])
    app.include_router(github.router, prefix=config.api.prefix, tags=["GITHUB"])
    app.include_router(chat.router, prefix=config.api.prefix + "/chat", tags=["CHAT"])
    app.include_router(wiki.router, prefix=config.api.prefix, tags=["WIKI"])
    app.include_router(
        graph.router, prefix=config.api.prefix + "/graph", tags=["GRAPH"]
    )

    app.include_router(
        notifications.router, prefix=config.api.prefix, tags=["NOTIFICATIONS"]
    )

    # Admin Routes — export must be registered BEFORE users to avoid /users/{user_id} catching /users/export
    from src.api.routes.admin import export as admin_export_routes
    from src.api.routes.admin import users as admin_users
    from src.api.routes.admin import stats as admin_stats

    app.include_router(
        admin_export_routes.router, prefix=config.api.prefix + "/admin", tags=["ADMIN"]
    )
    app.include_router(
        admin_users.router, prefix=config.api.prefix + "/admin", tags=["ADMIN"]
    )
    app.include_router(
        admin_stats.router, prefix=config.api.prefix + "/admin", tags=["ADMIN"]
    )

    from src.api.routes.admin import notifications as admin_notifications

    app.include_router(
        admin_notifications.router, prefix=config.api.prefix + "/admin", tags=["ADMIN"]
    )

    from src.api.routes.admin import repos as admin_repos_routes
    from src.api.routes.admin import jobs as admin_jobs_routes
    from src.api.routes.admin import chat as admin_chat_routes
    from src.api.routes.admin import feedback as admin_feedback_routes
    from src.api.routes.admin import github as admin_github_routes
    from src.api.routes.admin import settings as admin_settings_routes
    from src.api.routes.admin import audit_log as admin_audit_log_routes

    app.include_router(
        admin_repos_routes.router, prefix=config.api.prefix + "/admin", tags=["ADMIN"]
    )
    app.include_router(
        admin_jobs_routes.router, prefix=config.api.prefix + "/admin", tags=["ADMIN"]
    )
    app.include_router(
        admin_chat_routes.router, prefix=config.api.prefix + "/admin", tags=["ADMIN"]
    )
    app.include_router(
        admin_feedback_routes.router, prefix=config.api.prefix + "/admin", tags=["ADMIN"]
    )
    app.include_router(
        admin_github_routes.router, prefix=config.api.prefix + "/admin", tags=["ADMIN"]
    )
    app.include_router(
        admin_settings_routes.router, prefix=config.api.prefix + "/admin", tags=["ADMIN"]
    )
    app.include_router(
        admin_audit_log_routes.router, prefix=config.api.prefix + "/admin", tags=["ADMIN"]
    )

    static_dir = Path(os.path.dirname(__file__)).parent.parent / "static"
    static_dir.mkdir(parents=True, exist_ok=True)
    app.mount("/static", StaticFiles(directory=str(static_dir)), name="static")

    app.add_exception_handler(ClientError, handle_client_error)
    app.add_exception_handler(ServerError, handle_server_error)
    app.add_exception_handler(Exception, handle_unexpected_error)

    return app


__all__ = ["create_app"]
