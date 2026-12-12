
"""Advanced SQL security and Spark integration tests."""

import time

import pytest


def test_sql_result_accuracy(api_client):
    """Verify the exact contents of a SQL query result."""

    response = api_client.post(
        "/api/query",
        json={
            "query": "SELECT 1 AS test_value",
            "max_rows": 5
        }
    )

    assert response.status_code == 200

    data = response.json()

    assert data["columns"] == ["test_value"]
    assert data["row_count"] == 1
    assert data["truncated"] is False
    assert data["rows"] == [{"test_value": 1}]


def test_sql_result_truncation(api_client):
    """Verify that query results respect the row limit."""

    response = api_client.post(
        "/api/query",
        json={
            "query": (
                "SELECT generate_series(1, 10) "
                "AS test_value ORDER BY test_value"
            ),
            "max_rows": 5
        }
    )

    assert response.status_code == 200

    data = response.json()

    assert data["row_count"] == 5
    assert data["truncated"] is True
    assert len(data["rows"]) == 5

    assert data["rows"] == [
        {"test_value": number}
        for number in range(1, 6)
    ]


@pytest.mark.parametrize(
    "query",
    [
        "DELETE FROM nonexistent_test_table",
        "DROP TABLE nonexistent_test_table",
        "UPDATE nonexistent_test_table SET value = 1",
        "INSERT INTO nonexistent_test_table VALUES (1)"
    ]
)
def test_rejected_write_statements(api_client, query):
    """Verify that non-SELECT statements are rejected."""

    response = api_client.post(
        "/api/query",
        json={
            "query": query,
            "max_rows": 5
        }
    )

    assert response.status_code == 400
    assert (
        response.json()["detail"]
        == "Only SELECT queries are permitted."
    )


def test_rejected_multiple_statements(api_client):
    """Verify that multiple SQL statements are rejected."""

    response = api_client.post(
        "/api/query",
        json={
            "query": "SELECT 1; SELECT 2",
            "max_rows": 5
        }
    )

    assert response.status_code == 400
    assert (
        response.json()["detail"]
        == "Multiple SQL statements are not permitted."
    )


@pytest.mark.parametrize(
    "query",
    [
        "SELECT 1 -- test comment",
        "SELECT 1 /* test comment */"
    ]
)
def test_rejected_sql_comments(api_client, query):
    """Verify that SQL comments are rejected."""

    response = api_client.post(
        "/api/query",
        json={
            "query": query,
            "max_rows": 5
        }
    )

    assert response.status_code == 400
    assert (
        response.json()["detail"]
        == "SQL comments are not permitted."
    )


def test_spark_job_execution(api_client):
    """Submit, monitor, and validate a distributed Spark job."""

    number = 100
    expected_sum = number * (number + 1) // 2

    response = api_client.post(
        "/api/spark/jobs",
        json={"number": number}
    )

    assert response.status_code == 202
    assert response.headers["x-backend-instance"] == "instance-1"

    job = response.json()
    job_id = job["job_id"]

    assert job["number"] == number
    assert job["backend_instance"] == "instance-1"
    assert job["status"] in [
        "PENDING", "RUNNING", "COMPLETED"
    ]

    print(f"\nSpark job submitted: {job_id}")

    start_time = time.monotonic()
    deadline = start_time + 120

    while time.monotonic() < deadline:

        response = api_client.get(
            f"/api/spark/jobs/{job_id}"
        )

        assert response.status_code == 200
        assert (
            response.headers["x-backend-instance"]
            == "instance-1"
        )

        job = response.json()

        assert job["job_id"] == job_id

        if job["status"] == "FAILED":
            pytest.fail(
                f"Spark job failed: {job.get('error')}"
            )

        if job["status"] == "COMPLETED":

            result = job["result"]

            assert result["row_count"] == number
            assert result["sum"] == expected_sum
            assert result["spark_version"] == "3.5.6"

            elapsed = time.monotonic() - start_time

            print("Spark job completed successfully.")
            print(f"Rows processed: {result['row_count']}")
            print(f"Calculated sum: {result['sum']}")
            print(f"Polling time: {elapsed:.2f} seconds")

            return

        assert job["status"] in ["PENDING", "RUNNING"]

        time.sleep(2)

    pytest.fail(
        "Spark job did not complete within the polling deadline."
    )
