import os
from celery import Celery
from app.core.config import settings

# Initialize Celery app
celery_app = Celery(
    "identity_api",
    broker=settings.REDIS_URL,
    backend=settings.REDIS_URL,
)

# Configure Celery
celery_app.conf.update(
    task_serializer="json",
    accept_content=["json"],
    result_serializer="json",
    timezone="UTC",
    enable_utc=True,
    task_track_started=True,
    task_time_limit=30 * 60,  # 30 minutes hard limit
    task_soft_time_limit=25 * 60,  # 25 minutes soft limit
    worker_prefetch_multiplier=1,
)

# Auto-import tasks from app
celery_app.autodiscover_tasks(["app.tasks"])
