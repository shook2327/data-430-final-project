"""Diagnostic endpoints for proxy testing."""

import asyncio

from fastapi import APIRouter, Query
from fastapi.responses import JSONResponse


router = APIRouter(
    prefix="/api",
    tags=["Diagnostics"]
)


@router.get("/slow")
async def slow_response(
    seconds: float = Query(default=5, ge=0, le=120)
):
    """Simulate a slow backend response."""

    await asyncio.sleep(seconds)

    return {
        "status": "completed",
        "delay_seconds": seconds,
    }


@router.get("/fail")
async def failure_response(
    code: int = Query(default=500, ge=400, le=599)
):
    """Return a requested HTTP error status."""

    return JSONResponse(
        status_code=code,
        content={
            "status": "simulated_failure",
            "status_code": code,
        }
    )
