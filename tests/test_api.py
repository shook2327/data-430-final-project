
"""Functional integration tests for the DATA 430 Data API."""

import pytest


def test_health(api_client):
    """Verify application and dependency health."""
    response = api_client.get("/health")

    assert response.status_code == 200

    data = response.json()

    assert data["status"] == "healthy"
    assert data["postgresql"] is True
    assert data["spark"] is True
    assert data["instance"] in ["instance-1", "instance-2"]


def test_list_tables(api_client):
    """Verify PostgreSQL table retrieval."""
    response = api_client.get("/api/tables")

    assert response.status_code == 200

    data = response.json()

    assert data["table_count"] == len(data["tables"])
    assert data["table_count"] == 17
    assert "customers" in data["tables"]
    assert "products" in data["tables"]
    assert "orders" in data["tables"]


def test_table_schema(api_client):
    """Verify retrieval of a valid table schema."""
    response = api_client.get("/api/tables/products/schema")

    assert response.status_code == 200

    data = response.json()

    assert data["table"] == "products"
    assert len(data["columns"]) > 0


def test_nonexistent_table(api_client):
    """Verify that an unknown table returns HTTP 404."""
    response = api_client.get(
        "/api/tables/nonexistent_table_xyz/schema"
    )

    assert response.status_code == 404


def test_valid_sql_query(api_client):
    """Verify that a read-only SQL query succeeds."""
    response = api_client.post(
        "/api/query",
        json={
            "query": "SELECT * FROM products LIMIT 5",
            "max_rows": 5
        }
    )

    assert response.status_code == 200
    assert isinstance(response.json(), dict)


@pytest.mark.parametrize("max_rows", [0, 1001])
def test_invalid_row_limit(api_client, max_rows):
    """Verify rejection of invalid query row limits."""
    response = api_client.post(
        "/api/query",
        json={
            "query": "SELECT 1",
            "max_rows": max_rows
        }
    )

    assert response.status_code == 422


def test_empty_sql_query(api_client):
    """Verify that an empty SQL query is rejected."""
    response = api_client.post(
        "/api/query",
        json={
            "query": "",
            "max_rows": 5
        }
    )

    assert response.status_code == 422


@pytest.mark.parametrize("number", [0, 1000001])
def test_invalid_spark_input(api_client, number):
    """Verify rejection of invalid Spark job inputs."""
    response = api_client.post(
        "/api/spark/jobs",
        json={"number": number}
    )

    assert response.status_code == 422


def test_nonexistent_spark_job(api_client):
    """Verify that an unknown Spark job returns HTTP 404."""
    response = api_client.get(
        "/api/spark/jobs/nonexistent-job-id"
    )

    assert response.status_code == 404


def test_slow_endpoint(api_client):
    """Verify a short simulated delayed response."""
    response = api_client.get(
        "/api/slow",
        params={"seconds": 1}
    )

    assert response.status_code == 200

    data = response.json()

    assert data["status"] == "completed"
    assert data["delay_seconds"] == 1


def test_failure_endpoint(api_client):
    """Verify a simulated backend error response."""
    response = api_client.get(
        "/api/fail",
        params={"code": 400}
    )

    assert response.status_code == 400

    data = response.json()

    assert data["status"] == "simulated_failure"
    assert data["status_code"] == 400
