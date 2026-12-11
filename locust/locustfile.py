import uuid

from locust import HttpUser, between, task


class ConduitUser(HttpUser):
    """Locust load test user simulating typical RealWorld API traffic."""

    wait_time = between(0.5, 2.0)
    token: str | None = None

    def on_start(self) -> None:
        unique = uuid.uuid4().hex[:8]
        email = f"load_{unique}@example.com"
        username = f"load_{unique}"
        resp = self.client.post(
            "/api/users",
            json={
                "user": {
                    "username": username,
                    "email": email,
                    "password": "loadtestpassword123",
                }
            },
        )
        if resp.status_code == 201:
            self.token = resp.json()["user"]["token"]

    @property
    def auth_headers(self) -> dict[str, str]:
        if self.token:
            return {"Authorization": f"Token {self.token}"}
        return {}

    @task(5)
    def list_articles(self) -> None:
        self.client.get("/api/articles", headers=self.auth_headers)

    @task(3)
    def list_tags(self) -> None:
        self.client.get("/api/tags")

    @task(1)
    def create_article(self) -> None:
        if not self.token:
            return
        unique = uuid.uuid4().hex[:6]
        self.client.post(
            "/api/articles",
            json={
                "article": {
                    "title": f"Load Test Article {unique}",
                    "description": "Performance benchmark article",
                    "body": "Body content for Locust load testing.",
                    "tagList": ["loadtest", "fastapi"],
                }
            },
            headers=self.auth_headers,
        )
