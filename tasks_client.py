import os
from datetime import datetime
from zoneinfo import ZoneInfo

from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build

SCOPES = ["https://www.googleapis.com/auth/tasks"]
TOKEN_FILE = "token.json"
CANVAS_LIST_NAME = "Canvas"
BRT = ZoneInfo("America/Sao_Paulo")


class TasksClient:
    def __init__(self, client_secret_file: str):
        self._service = self._authenticate(client_secret_file)
        self._list_id = self._get_or_create_list()

    def _authenticate(self, client_secret_file: str):
        creds = None
        if os.path.exists(TOKEN_FILE):
            creds = Credentials.from_authorized_user_file(TOKEN_FILE, SCOPES)
        if not creds or not creds.valid:
            if creds and creds.expired and creds.refresh_token:
                creds.refresh(Request())
            else:
                flow = InstalledAppFlow.from_client_secrets_file(client_secret_file, SCOPES)
                creds = flow.run_local_server(port=0)
            with open(TOKEN_FILE, "w") as f:
                f.write(creds.to_json())
        return build("tasks", "v1", credentials=creds)

    def _get_or_create_list(self) -> str:
        result = self._service.tasklists().list(maxResults=100).execute()
        for lst in result.get("items", []):
            if lst["title"] == CANVAS_LIST_NAME:
                return lst["id"]
        created = self._service.tasklists().insert(body={"title": CANVAS_LIST_NAME}).execute()
        return created["id"]

    def create_task(self, title: str, notes: str, due_at: str | None) -> str:
        body = {"title": title, "notes": notes}
        if due_at:
            body["due"] = _to_due_date(due_at)
        result = self._service.tasks().insert(tasklist=self._list_id, body=body).execute()
        return result["id"]

    def update_task(self, task_id: str, title: str, notes: str, due_at: str | None) -> None:
        body = {"id": task_id, "title": title, "notes": notes}
        if due_at:
            body["due"] = _to_due_date(due_at)
        self._service.tasks().update(
            tasklist=self._list_id, task=task_id, body=body
        ).execute()


def _to_due_date(due_at: str) -> str:
    """Convert Canvas due_at (UTC) to Google Tasks due format (date in BRT, midnight UTC).

    Google Tasks ignores the time portion of 'due' — only the date matters.
    We convert to BRT first to get the correct local date before zeroing the time.
    """
    dt_brt = datetime.fromisoformat(due_at.replace("Z", "+00:00")).astimezone(BRT)
    return dt_brt.strftime("%Y-%m-%dT00:00:00.000Z")
