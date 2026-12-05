"""Spark job submission and status endpoints."""

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field

from .. import spark


router = APIRouter(
    prefix="/api/spark",
    tags=["Spark"]
)


class SparkJobRequest(BaseModel):
    number: int = Field(
        default=100,
        ge=1,
        le=1000000
    )


@router.post("/jobs", status_code=202)
async def submit_spark_job(request: SparkJobRequest):
    """Submit a distributed Spark calculation."""

    if not await spark.check_spark():
        raise HTTPException(
            status_code=503,
            detail="Spark cluster unavailable."
        )

    try:
        return await spark.submit_job(request.number)

    except ValueError as error:
        raise HTTPException(
            status_code=400,
            detail=str(error)
        )


@router.get("/jobs/{id}")
async def spark_job_status(id: str):
    """Retrieve the current status of a Spark job."""

    job = spark.get_job(id)

    if job is None:
        raise HTTPException(
            status_code=404,
            detail="Spark job not found."
        )

    return job
