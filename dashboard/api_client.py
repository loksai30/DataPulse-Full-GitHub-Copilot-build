import os

import httpx


class APIClient:
    def __init__(self) -> None:
        self.base_url = os.getenv("DATAPULSE_API_URL", "http://localhost:8000").rstrip("/")
        self.headers = {"X-API-Key": os.getenv("DATAPULSE_API_KEY", "development-only-change-me")}

    def get(self, path: str, **params):
        response = httpx.get(
            f"{self.base_url}{path}", headers=self.headers, params=params, timeout=15
        )
        response.raise_for_status()
        return response.json()

    def post(self, path: str, payload: dict | None = None, **params):
        response = httpx.post(
            f"{self.base_url}{path}", headers=self.headers, json=payload, params=params, timeout=30
        )
        response.raise_for_status()
        return response.json() if response.content else None

    def patch(self, path: str, payload: dict):
        response = httpx.patch(
            f"{self.base_url}{path}", headers=self.headers, json=payload, timeout=15
        )
        response.raise_for_status()
        return response.json()

    def delete(self, path: str):
        response = httpx.delete(f"{self.base_url}{path}", headers=self.headers, timeout=15)
        response.raise_for_status()
        return None
