import os
from celery import Celery

REDIS_URL = os.environ.get("REDIS_URL", "redis://localhost:6379/0")

celery_app = Celery(
    "dispatch",
    broker=REDIS_URL,
    backend=REDIS_URL,
)

celery_app.conf.task_routes = {"app.tasks.*": {"queue": "default"}}
celery_app.autodiscover_tasks(["app"])
