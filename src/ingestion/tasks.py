from celery import Celery
import os

celery_app = Celery(
    "sentinel_tasks",
    broker=os.getenv("REDIS_URI", "redis://localhost:6379/0"),
    backend=os.getenv("REDIS_URI", "redis://localhost:6379/0")
)

# Configure task execution limits
celery_app.conf.update(
    task_serializer="json",
    accept_content=["json"],
    result_serializer="json",
    task_acks_late=True, # Guarantee at-least-once delivery if worker crashes mid-task
    worker_prefetch_multiplier=1
)

@celery_app.task(
    bind=True,
    autoretry_for=(Exception,), # Automatically retry transient LLM / Network API errors
    retry_backoff=True,        # Exponential backoff (2s, 4s, 8s, 16s...)
    max_retries=5
)
def process_event_task(self, raw_payload: str):
    """
    Executes the exact same IngestionWorker domain logic inside a Celery worker.
    """
    # Reuses our clean, isolated domain logic from Phase 2
    from src.ingestion.worker_factory import get_worker_instance
    worker = get_worker_instance()
    success = worker.process_single_event(raw_payload)
    if not success:
        raise Exception("Event processing failed, triggering Celery retry...")