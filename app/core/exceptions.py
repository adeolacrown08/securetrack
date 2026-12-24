import logging

from fastapi import FastAPI, Request, status
from fastapi.responses import JSONResponse
from sqlalchemy.exc import (
    IntegrityError,
    OperationalError,
    SQLAlchemyError,
)
from sqlalchemy.exc import TimeoutError as DatabaseTimeoutError

logger = logging.getLogger("securetrack.database")


def log_database_error(
    request: Request,
    error: SQLAlchemyError,
    event: str,
) -> None:
    original_error = getattr(error, "orig", None)
    sqlstate = getattr(original_error, "sqlstate", None)

    route = request.scope.get("route")
    route_path = getattr(route, "path", "unknown")

    logger.error(
        "event=%s method=%s route=%s exception=%s sqlstate=%s",
        event,
        request.method,
        route_path,
        type(error).__name__,
        sqlstate,
    )


async def integrity_error_handler(
    request: Request,
    error: IntegrityError,
) -> JSONResponse:
    log_database_error(
        request,
        error,
        "database_integrity_error",
    )

    sqlstate = getattr(error.orig, "sqlstate", None)

    if sqlstate == "23505":
        return JSONResponse(
            status_code=status.HTTP_409_CONFLICT,
            content={"detail": "Resource conflict"},
        )

    return JSONResponse(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        content={"detail": "Internal server error"},
    )


async def database_unavailable_handler(
    request: Request,
    error: SQLAlchemyError,
) -> JSONResponse:
    log_database_error(
        request,
        error,
        "database_unavailable",
    )

    return JSONResponse(
        status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
        content={"detail": "Service temporarily unavailable"},
    )


async def database_error_handler(
    request: Request,
    error: SQLAlchemyError,
) -> JSONResponse:
    log_database_error(
        request,
        error,
        "unexpected_database_error",
    )

    return JSONResponse(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        content={"detail": "Internal server error"},
    )


def register_exception_handlers(app: FastAPI) -> None:
    app.add_exception_handler(
        IntegrityError,
        integrity_error_handler,
    )

    app.add_exception_handler(
        OperationalError,
        database_unavailable_handler,
    )

    app.add_exception_handler(
        DatabaseTimeoutError,
        database_unavailable_handler,
    )

    app.add_exception_handler(
        SQLAlchemyError,
        database_error_handler,
    )
