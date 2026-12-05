"""Spark connectivity and asynchronous job management."""

import asyncio
import os
import threading
import uuid
from datetime import datetime, timezone

from pyspark.sql import SparkSession


JOBS = {}
TASKS = set()
JOB_LOCK = asyncio.Lock()


def utc_now():
    """Return the current UTC timestamp."""
    return datetime.now(timezone.utc).isoformat()


def check_spark_sync():
    """Check the Spark master's HTTP status endpoint."""
    import json
    from urllib.request import urlopen

    url = os.getenv(
        "SPARK_STATUS_URL",
        "http://spark-master:8080/json/"
    )

    try:
        with urlopen(url, timeout=1) as response:
            status = json.load(response)

        return (
            status.get("status") == "ALIVE"
            and any(
                worker.get("state") == "ALIVE"
                for worker in status.get("workers", [])
            )
        )
    except Exception:
        return False


async def check_spark():
    """Check Spark availability without blocking FastAPI."""
    return await asyncio.to_thread(check_spark_sync)


def run_calculation(job_id, number):
    """Execute a small distributed Spark calculation."""

    spark = None

    try:
        spark = (
            SparkSession.builder
            .appName(f"FinalProject-{job_id[:8]}")
            .master(os.environ["SPARK_MASTER"])
            .config("spark.executor.memory", "512m")
            .config("spark.executor.cores", "1")
            .config("spark.cores.max", "1")
            .config("spark.ui.enabled", "false")
            .getOrCreate()
        )

        spark.sparkContext.setLogLevel("ERROR")

        df = spark.range(1, number + 1)

        return {
            "row_count": df.count(),
            "sum": df.groupBy().sum("id").first()[0],
            "spark_version": spark.version,
        }

    finally:
        if spark is not None:
            spark.stop()


async def run_job(job_id, number):
    """Run a submitted Spark job in a background thread."""

    async with JOB_LOCK:
        JOBS[job_id]["status"] = "RUNNING"
        JOBS[job_id]["started_at"] = utc_now()

        try:
            result = await asyncio.to_thread(
                run_calculation, job_id, number
            )

            JOBS[job_id]["result"] = result
            JOBS[job_id]["status"] = "COMPLETED"

        except Exception:
            JOBS[job_id]["status"] = "FAILED"
            JOBS[job_id]["error"] = (
                "Spark job execution failed."
            )

        finally:
            JOBS[job_id]["finished_at"] = utc_now()


async def submit_job(number=100):
    """Register and schedule a new Spark job."""

    if not 1 <= number <= 1000000:
        raise ValueError(
            "Number must be between 1 and 1000000."
        )

    job_id = str(uuid.uuid4())

    JOBS[job_id] = {
        "job_id": job_id,
        "status": "PENDING",
        "number": number,
        "submitted_at": utc_now(),
        "backend_instance": os.getenv(
            "BACKEND_INSTANCE", "instance-1"
        ),
        "result": None,
    }

    task = asyncio.create_task(run_job(job_id, number))
    TASKS.add(task)
    task.add_done_callback(TASKS.discard)

    return JOBS[job_id].copy()


def get_job(job_id):
    """Retrieve a job from the in-memory registry."""
    job = JOBS.get(job_id)
    return job.copy() if job is not None else None
