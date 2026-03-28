import json
import logging
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

from canvas_client import CanvasClient
from tasks_client import TasksClient
from llm_client import LLMClient
import state as state_store

log = logging.getLogger(__name__)

BRT = ZoneInfo("America/Sao_Paulo")
EXAMPLES_FILE = Path("llm_examples.json")


def run(canvas: CanvasClient, tasks: TasksClient, llm: LLMClient) -> None:
    st = state_store.load()
    examples = _load_examples()

    courses = {str(c["id"]): c for c in canvas.get_active_courses()}
    log.info("%d cursos ativos encontrados", len(courses))

    todo_items = canvas.get_todo_items()
    log.info("%d itens pendentes no todo", len(todo_items))

    for item in todo_items:
        if item.get("type") != "submitting":
            continue

        course_id = str(item.get("course_id", ""))
        if course_id not in courses:
            continue

        course = courses[course_id]
        alias = _resolve_alias(course_id, course.get("name", ""), llm, examples, st)
        if not alias:
            log.warning("curso %s sem alias — item ignorado", course_id)
            continue

        assignment = item["assignment"]
        _sync_item(assignment, course_id, alias, tasks, llm, st)

    state_store.save(st)
    log.info("estado salvo")


def _resolve_alias(
    course_id: str,
    full_name: str,
    llm: LLMClient,
    examples: list[dict],
    st: dict,
) -> str | None:
    if course_id in st["course_aliases"]:
        return st["course_aliases"][course_id]

    log.info("gerando alias para: %r", full_name)
    alias = llm.generate_course_alias(full_name, examples)
    if alias:
        st["course_aliases"][course_id] = alias
        log.info("  alias gerado: %r", alias)
    else:
        log.error("falha ao gerar alias para curso %s", course_id)
    return alias


def _sync_item(
    assignment: dict,
    course_id: str,
    alias: str,
    tasks: TasksClient,
    llm: LLMClient,
    st: dict,
) -> None:
    item_key = f"{course_id}_{assignment['id']}"
    title = f"[{alias}] - {assignment['name']}"
    due_at = assignment.get("due_at")
    link = assignment.get("html_url", "")

    summary = _maybe_summarize(assignment.get("description") or "", llm)
    notes = _build_notes(due_at, link, summary)

    existing = st["tasks"].get(item_key)
    if existing:
        updated_at = assignment.get("updated_at", "")
        if existing.get("updated_at") == updated_at:
            return  # nada mudou
        log.info("  atualizando task: %s", title)
        tasks.update_task(existing["google_task_id"], title, notes, due_at)
        st["tasks"][item_key]["updated_at"] = updated_at
    else:
        log.info("  criando task: %s", title)
        google_task_id = tasks.create_task(title, notes, due_at)
        st["tasks"][item_key] = {
            "google_task_id": google_task_id,
            "updated_at": assignment.get("updated_at", ""),
        }


def _maybe_summarize(html: str, llm: LLMClient) -> str | None:
    if not html or not html.strip():
        return None
    return llm.summarize_description(html)


def _build_notes(due_at: str | None, link: str, summary: str | None) -> str:
    lines = []
    if due_at:
        dt_brt = datetime.fromisoformat(due_at.replace("Z", "+00:00")).astimezone(BRT)
        lines.append(f"Due: {dt_brt.strftime('%Y-%m-%d %H:%M')}")
    lines.append(f"Link: {link}")
    if summary:
        lines.append(f"Resumo: {summary}")
    return "\n".join(lines)


def _load_examples() -> list[dict]:
    if EXAMPLES_FILE.exists():
        return json.loads(EXAMPLES_FILE.read_text(encoding="utf-8"))
    return []
