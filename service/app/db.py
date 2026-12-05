"""Asynchronous PostgreSQL database access."""

import os
import re

import asyncpg


POOL = None

ALLOWED_TABLES = (
    "customers",
    "orders",
    "products",
    "daily_sales",
    "monthly_sales",
    "category_sales",
    "customer_analytics",
    "inventory_status",
    "category_prices",
    "customer_category_sales",
    "customer_type_distribution",
    "discount_summary",
    "order_status_summary",
    "payment_method_summary",
    "product_sales",
    "revenue_by_city",
    "revenue_by_customer_type",
)


async def connect_db():
    """Initialize the PostgreSQL connection pool."""
    global POOL

    if POOL is None:
        POOL = await asyncpg.create_pool(
            dsn=os.environ["POSTGRES_DSN"],
            min_size=1,
            max_size=5,
            command_timeout=10,
        )


async def close_db():
    """Close the connection pool."""
    global POOL

    if POOL is not None:
        await POOL.close()
        POOL = None


def get_pool():
    """Return the initialized connection pool."""
    if POOL is None:
        raise RuntimeError("Database pool is not initialized.")

    return POOL


async def check_db():
    """Verify database connectivity using a real query."""
    try:
        async with get_pool().acquire() as conn:
            result = await conn.fetchval("SELECT 1")
            return result == 1
    except Exception:
        return False


async def list_tables():
    """Return the available project data tables."""
    schema = os.getenv("POSTGRES_SCHEMA", "public")

    sql = """
        SELECT table_name
        FROM information_schema.tables
        WHERE table_schema = $1
          AND table_type = 'BASE TABLE'
          AND table_name = ANY($2::text[])
        ORDER BY table_name
    """

    async with get_pool().acquire() as conn:
        rows = await conn.fetch(
            sql, schema, list(ALLOWED_TABLES)
        )

    return [row["table_name"] for row in rows]


async def get_table_schema(table_name):
    """Return column names and data types."""

    if table_name not in ALLOWED_TABLES:
        raise ValueError("Table is not available.")

    schema = os.getenv("POSTGRES_SCHEMA", "public")

    sql = """
        SELECT
            column_name,
            data_type,
            is_nullable
        FROM information_schema.columns
        WHERE table_schema = $1
          AND table_name = $2
        ORDER BY ordinal_position
    """

    async with get_pool().acquire() as conn:
        rows = await conn.fetch(sql, schema, table_name)

    return [dict(row) for row in rows]


def validate_query(query):
    """Reject queries other than single SELECT statements."""

    query = query.strip().rstrip(";").strip()

    if not re.match(r"^SELECT\b", query, re.IGNORECASE):
        raise ValueError("Only SELECT queries are permitted.")

    if ";" in query:
        raise ValueError("Multiple SQL statements are not permitted.")

    if "--" in query or "/*" in query:
        raise ValueError("SQL comments are not permitted.")

    return query


async def execute_query(query, max_rows=1000):
    """Execute a read-only query with a result limit."""

    query = validate_query(query)

    if not 1 <= max_rows <= 1000:
        raise ValueError("max_rows must be between 1 and 1000.")

    async with get_pool().acquire() as conn:
        async with conn.transaction(readonly=True):
            statement = await conn.prepare(query)
            columns = [a.name for a in statement.get_attributes()]
            cursor = await statement.cursor()
            rows = await cursor.fetch(max_rows + 1)

    return {
        "columns": columns,
        "row_count": min(len(rows), max_rows),
        "truncated": len(rows) > max_rows,
        "rows": [dict(row) for row in rows[:max_rows]],
    }
