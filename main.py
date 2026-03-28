import logging
import logging.handlers
import os
from dotenv import load_dotenv

from canvas_client import CanvasClient
from tasks_client import TasksClient
from llm_client import LLMClient
import sync

LOG_FILE = "canvas_tasks.log"


def _setup_logging() -> None:
    formatter = logging.Formatter(
        fmt="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
    )

    file_handler = logging.handlers.RotatingFileHandler(
        LOG_FILE, maxBytes=1_000_000, backupCount=3, encoding="utf-8"
    )
    file_handler.setFormatter(formatter)

    stream_handler = logging.StreamHandler()
    stream_handler.setFormatter(formatter)

    logging.basicConfig(level=logging.INFO, handlers=[file_handler, stream_handler])

    # silenciar logs verbosos de bibliotecas externas
    logging.getLogger("httpx").setLevel(logging.WARNING)
    logging.getLogger("httpcore").setLevel(logging.WARNING)
    logging.getLogger("litellm").setLevel(logging.WARNING)
    logging.getLogger("googleapiclient").setLevel(logging.WARNING)


def main() -> None:
    _setup_logging()
    log = logging.getLogger(__name__)

    load_dotenv()

    canvas_base_url = os.environ["CANVAS_BASE_URL"]
    canvas_token = os.environ["CANVAS_ACCESS_TOKEN"]
    google_secret_file = os.environ["GOOGLE_CLIENT_SECRET_FILE"]
    llm_api_key = os.environ["LLM_API_KEY"]
    llm_model = os.environ["LLM_MODEL"]

    log.info("iniciando sincronização")

    canvas = CanvasClient(canvas_base_url, canvas_token)
    tasks = TasksClient(google_secret_file)
    llm = LLMClient(llm_api_key, llm_model)

    sync.run(canvas, tasks, llm)

    log.info("sincronização concluída")


if __name__ == "__main__":
    main()
