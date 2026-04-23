"""Celery application for background workers."""

from __future__ import annotations

import os
from datetime import timedelta

from celery import Celery

from app.config import get_settings

settings = get_settings()

celery_app = Celery(
    "reseller",
    broker=os.environ.get("CELERY_BROKER_URL", settings.celery_broker_url),
    backend=os.environ.get("CELERY_RESULT_BACKEND", settings.celery_result_backend),
)

celery_app.conf.update(
    task_serializer="json",
    accept_content=["json"],
    result_serializer="json",
    timezone="UTC",
    enable_utc=True,
    beat_schedule={
        "run-due-collections": {
            "task": "tasks.collection.run_due_collections",
            "schedule": timedelta(seconds=60),
        },
    },
)

import tasks.collection  # noqa: E402,F401 — register tasks
