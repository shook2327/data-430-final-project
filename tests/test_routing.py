
"""Envoy routing and load balancing integration tests."""

import os

import httpx
import pytest


def test_load_balancing(api_client):
    """Verify that traffic reaches both backend instances."""

    instances = []

    for _ in range(20):
        response = api_client.get("/health")

        assert response.status_code == 200

        instance = response.json()["instance"]
        instances.append(instance)

    assert set(instances) == {"instance-1", "instance-2"}

    print("\nBackend request distribution:")
    print(f"Instance 1: {instances.count('instance-1')}")
    print(f"Instance 2: {instances.count('instance-2')}")


def test_backend_instance_header(api_client):
    """Verify the backend identification header."""

    response = api_client.get("/health")

    assert response.status_code == 200
    assert "x-backend-instance" in response.headers
    assert (
        response.headers["x-backend-instance"]
        == response.json()["instance"]
    )


def test_request_id_header(api_client):
    """Verify that Envoy provides a request ID."""

    response = api_client.get("/health")

    assert response.status_code == 200
    assert "x-request-id" in response.headers
    assert response.headers["x-request-id"]


def test_unique_request_ids(api_client):
    """Verify that separate requests receive unique IDs."""

    request_ids = []

    for _ in range(5):
        response = api_client.get("/health")

        assert response.status_code == 200

        request_ids.append(
            response.headers["x-request-id"]
        )

    assert len(set(request_ids)) == 5


def test_dedicated_spark_routing(api_client):
    """Verify that Spark requests route to instance 1."""

    for _ in range(5):
        response = api_client.get(
            "/api/spark/jobs/nonexistent-job-id"
        )

        assert response.status_code == 404
        assert (
            response.headers["x-backend-instance"]
            == "instance-1"
        )


@pytest.mark.parametrize(
    "url, expected_instance",
    [
        (
            os.getenv(
                "SIDECAR_1_URL",
                "http://localhost:15001"
            ),
            "instance-1"
        ),
        (
            os.getenv(
                "SIDECAR_2_URL",
                "http://localhost:15002"
            ),
            "instance-2"
        )
    ]
)
def test_sidecar_health(url, expected_instance):
    """Verify each sidecar independently."""

    with httpx.Client(
        base_url=url,
        timeout=10.0,
        trust_env=False
    ) as client:

        response = client.get("/health")

        assert response.status_code == 200

        data = response.json()

        assert data["status"] == "healthy"
        assert data["instance"] == expected_instance
        assert data["postgresql"] is True
        assert data["spark"] is True
