"""Locust user behavior definitions for API load testing."""
import random
from locust import HttpUser, task, between
from config import settings


class APIUser(HttpUser):
    wait_time = between(0.5, 1.5)
    host = settings.DEFAULT_HOST

    def on_start(self):
        """Called when a simulated user starts."""
        self.client.get("/")  # warm-up

    @task(3)
    def get_users(self):
        """GET /users - fetch all users."""
        with self.client.get("/users", name="/users", catch_response=True) as resp:
            if resp.status_code == 200:
                resp.success()
            else:
                resp.failure(f"Expected 200, got {resp.status_code}")

    @task(3)
    def get_user_by_id(self):
        """GET /users/{id} - fetch a random user."""
        user_id = random.randint(1, 10)
        with self.client.get(f"/users/{user_id}", name="/users/{id}", catch_response=True) as resp:
            if resp.status_code == 200:
                resp.success()
            else:
                resp.failure(f"Expected 200, got {resp.status_code}")

    @task(2)
    def create_post(self):
        """POST /posts - create a new post."""
        payload = {
            "title": f"Test Post {random.randint(1, 1000)}",
            "body": "This is a test post body.",
            "userId": random.randint(1, 10),
        }
        with self.client.post("/posts", json=payload, name="/posts", catch_response=True) as resp:
            if resp.status_code == 201:
                resp.success()
            else:
                resp.failure(f"Expected 201, got {resp.status_code}")

    @task(1)
    def delete_post(self):
        """DELETE /posts/{id} - delete a random post."""
        post_id = random.randint(1, 100)
        with self.client.delete(f"/posts/{post_id}", name="/posts/{id}", catch_response=True) as resp:
            if resp.status_code == 200:
                resp.success()
            else:
                resp.failure(f"Expected 200, got {resp.status_code}")
