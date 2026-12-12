
"""Locust performance tests for the DATA 430 Data API."""

from locust import HttpUser, task, between


class DataAPIUser(HttpUser):
    """Simulate users accessing the API through Envoy."""

    wait_time = between(0.5, 1.5)

    @task(4)
    def check_health(self):
        """Verify application health."""

        with self.client.get(
            "/health",
            name="/health",
            catch_response=True,
            timeout=20
        ) as response:

            if response.status_code == 200:
                data = response.json()

                if (
                    data.get("status") != "healthy"
                    or data.get("postgresql") is not True
                    or data.get("spark") is not True
                ):
                    response.failure("Unhealthy application")

    @task(3)
    def list_tables(self):
        """Retrieve available PostgreSQL tables."""

        with self.client.get(
            "/api/tables",
            name="/api/tables",
            catch_response=True,
            timeout=20
        ) as response:

            if response.status_code == 200:
                data = response.json()

                if data.get("table_count") != 17:
                    response.failure("Unexpected table count")

    @task(2)
    def retrieve_schema(self):
        """Retrieve the products table schema."""

        with self.client.get(
            "/api/tables/products/schema",
            name="/api/tables/products/schema",
            catch_response=True,
            timeout=20
        ) as response:

            if response.status_code == 200:
                data = response.json()

                if not data.get("columns"):
                    response.failure("Missing schema columns")

    @task(3)
    def execute_query(self):
        """Execute a small read-only PostgreSQL query."""

        with self.client.post(
            "/api/query",
            name="/api/query",
            json={
                "query": "SELECT * FROM products LIMIT 10",
                "max_rows": 10
            },
            catch_response=True,
            timeout=20
        ) as response:

            if response.status_code == 200:
                data = response.json()

                if data.get("row_count") != 10:
                    response.failure("Unexpected query row count")
