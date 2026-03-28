import httpx


class CanvasClient:
    def __init__(self, base_url: str, token: str):
        self._base = base_url.rstrip("/") + "/api/v1"
        self._headers = {"Authorization": f"Bearer {token}"}

    def _paginate(self, path: str, params: dict | None = None) -> list[dict]:
        """Fetch all pages from a paginated Canvas endpoint."""
        results = []
        url = f"{self._base}{path}"
        while url:
            resp = httpx.get(url, headers=self._headers, params=params, timeout=30)
            resp.raise_for_status()
            results.extend(resp.json())
            params = None  # params are encoded in the next URL
            url = self._next_url(resp.headers.get("Link", ""))
        return results

    def _next_url(self, link_header: str) -> str | None:
        for part in link_header.split(","):
            if 'rel="next"' in part:
                return part.split(";")[0].strip().strip("<>")
        return None

    def get_active_courses(self) -> list[dict]:
        return self._paginate("/courses", {"enrollment_state": "active", "per_page": 100})

    def get_todo_items(self) -> list[dict]:
        """Return all pending todo items (assignments/quizzes to submit) across all courses."""
        return self._paginate("/users/self/todo", {"per_page": 100})
