from os import getenv
from pathlib import Path
from time import sleep

from celery import Celery


redis_url = getenv("REDIS_URL")
data_dir = Path(getenv("CELERY_DATA_DIR", Path(__file__).with_name(".celery"))).resolve()

if redis_url:
    celery_app = Celery("api_kt", broker=redis_url, backend=redis_url)
else:
    queue_dir = data_dir / "queue"
    queue_dir.mkdir(parents=True, exist_ok=True)
    celery_app = Celery(
        "api_kt",
        broker="filesystem://",
        backend=f"db+sqlite:///{(data_dir / 'results.db').as_posix()}",
    )
    celery_app.conf.broker_transport_options = {
        "data_folder_in": str(queue_dir),
        "data_folder_out": str(queue_dir),
        "control_folder": str(data_dir / "control"),
    }


@celery_app.task
def prepare_welcome(user_id: int) -> dict:
    sleep(float(getenv("WELCOME_DELAY_SECONDS", "5")))
    return {"user_id": user_id, "message": "Приветственное письмо подготовлено"}
