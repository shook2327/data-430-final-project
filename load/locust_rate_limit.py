
"""Dedicated Envoy rate limiter stress test."""

from locust import HttpUser, task, constant


class RateLimitUser(HttpUser):
    """Generate rapid requests to exercise rate limiting."""

    wait_time = constant(0.1)

    @task
    def stress_health_endpoint(self):
        """Distinguish accepted and rate-limited requests."""

        with self.client.get(
            "/health",
            name="/health - rate limit test",
            catch_response=True,
            timeout=20
        ) as response:

            if response.status_code == 200:
                data = response.json()

                if data.get("status") == "healthy":
                    response.success()
                else:
                    response.failure("Unhealthy application")

            elif response.status_code == 429:
                response.failure("Expected rate limit: HTTP 429")

            else:
                response.failure(
                    f"Unexpected HTTP {response.status_code}"
                )
