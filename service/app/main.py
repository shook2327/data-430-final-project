"""DATA 430 Final Project FastAPI application."""

import asyncio
import logging
import os
import time
import uuid
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse

from . import db, spark
from .routes import database, spark_jobs, diagnostics


logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("data-api")

INSTANCE = os.getenv(
    "BACKEND_INSTANCE",
    "instance-1"
)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Manage application startup and shutdown."""

    logger.info("Starting backend: %s", INSTANCE)

    try:
        await db.connect_db()
        logger.info("PostgreSQL connection pool initialized.")
    except Exception:
        logger.warning("PostgreSQL unavailable at startup.")

    try:
        yield
    finally:
        await db.close_db()
        logger.info("Backend shutdown: %s", INSTANCE)


app = FastAPI(
    title="DATA 430 Data API",
    description=(
        "REST API for PostgreSQL and Apache Spark "
        "behind Envoy gateway and sidecar proxies."
    ),
    version="1.0.0",
    lifespan=lifespan
)


@app.middleware("http")
async def identify_instance(
    request: Request,
    call_next
):
    """Identify the backend and log request details."""

    started = time.perf_counter()

    request_id = request.headers.get(
        "x-request-id",
        str(uuid.uuid4())
    )

    try:
        response = await call_next(request)

    except Exception:
        logger.exception("Unexpected application error.")

        response = JSONResponse(
            status_code=500,
            content={"detail": "Internal server error."}
        )

    response.headers["X-Backend-Instance"] = INSTANCE
    response.headers["X-Request-ID"] = request_id

    duration = (time.perf_counter() - started) * 1000

    logger.info(
        "instance=%s request_id=%s method=%s "
        "path=%s status=%s duration_ms=%.2f",
        INSTANCE,
        request_id,
        request.method,
        request.url.path,
        response.status_code,
        duration,
    )

    return response


@app.get("/health", tags=["Health"])
async def health():
    """Verify both PostgreSQL and Spark availability."""

    if db.POOL is None:
        try:
            await asyncio.wait_for(
                db.connect_db(),
                timeout=1
            )
        except Exception:
            pass

    postgres_ok, spark_ok = await asyncio.gather(
        db.check_db(),
        spark.check_spark()
    )

    healthy = postgres_ok and spark_ok

    return JSONResponse(
        status_code=200 if healthy else 503,
        content={
            "status": "healthy" if healthy else "unhealthy",
            "instance": INSTANCE,
            "postgresql": postgres_ok,
            "spark": spark_ok,
        }
    )


app.include_router(database.router)
app.include_router(spark_jobs.router)
app.include_router(diagnostics.router)
