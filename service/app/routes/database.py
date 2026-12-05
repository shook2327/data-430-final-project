"""PostgreSQL REST API endpoints."""

import asyncpg

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field

from .. import db


router = APIRouter(prefix="/api", tags=["PostgreSQL"])


class QueryRequest(BaseModel):
    query: str = Field(min_length=1, max_length=10000)
    max_rows: int = Field(default=100, ge=1, le=1000)


@router.get("/tables")
async def tables():
    """List available project data tables."""
    try:
        result = await db.list_tables()

        return {
            "table_count": len(result),
            "tables": result,
        }

    except Exception:
        raise HTTPException(
            status_code=503,
            detail="Database unavailable."
        )


@router.get("/tables/{name}/schema")
async def table_schema(name: str):
    """Return the columns and types of a table."""
    try:
        columns = await db.get_table_schema(name)

        if not columns:
            raise HTTPException(
                status_code=404,
                detail="Table not found."
            )

        return {
            "table": name,
            "columns": columns,
        }

    except ValueError as error:
        raise HTTPException(
            status_code=404,
            detail=str(error)
        )

    except HTTPException:
        raise

    except Exception:
        raise HTTPException(
            status_code=503,
            detail="Database unavailable."
        )


@router.post("/query")
async def query_database(request: QueryRequest):
    """Execute a read-only SQL query."""
    try:
        return await db.execute_query(
            request.query,
            request.max_rows
        )

    except ValueError as error:
        raise HTTPException(
            status_code=400,
            detail=str(error)
        )

    except asyncpg.InsufficientPrivilegeError:
        raise HTTPException(
            status_code=403,
            detail="Access to this data is not permitted."
        )

    except asyncpg.PostgresConnectionError:
        raise HTTPException(
            status_code=503,
            detail="Database unavailable."
        )

    except asyncpg.PostgresError:
        raise HTTPException(
            status_code=400,
            detail="SQL query rejected by PostgreSQL."
        )

    except Exception:
        raise HTTPException(
            status_code=503,
            detail="Unable to execute database query."
        )
