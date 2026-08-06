import logging
import os

from fastapi import APIRouter, FastAPI, HTTPException, Depends
from pydantic import BaseModel, Field

from src.ingestion.tasks import process_event_task
from src.queue.base import EventQueue
from src.queue.redis_queue import RedisEventQueue

app = FastAPI(title="Incident graph Event Ingestion Webhook")
router = APIRouter()

class StreamingEvent(BaseModel):
    event_id: str = Field(..., description="Unique ID for the commit, PR, or Slack message")
    source: str = Field(..., description="Origin system: e.g., 'github', 'slack', 'pagerduty'")
    author: str = Field(..., description="The user who triggered the event")
    content: str = Field(..., description="The raw commit message, PR description, or chat text")
    timestamp: str = Field(..., description="ISO-8601 timestamp")


REDIS_HOST = os.getenv("REDIS_HOST", "localhost")
REDIS_PORT = int(os.getenv("REDIS_PORT", 6379))
queue_adapter = RedisEventQueue(host=REDIS_HOST, port=REDIS_PORT)


def get_event_queue() -> EventQueue:
    """
    Dependency Injection Provider bound to the IEventQueue interface.
    Enables zero-code-change mocking during pytest testing.
    """
    return queue_adapter


@router.post("/webhook/event", status_code=202)
async def ingest_event(
        event: StreamingEvent,
        queue: EventQueue = Depends(get_event_queue)  # <--- Strictly depends on Abstract Interface (DIP)
):
    try:
        payload = event.model_dump_json()

        process_event_task.delay(payload)

        logging.info(f"Queued event {event.event_id} from {event.author}")
        return {"status": "queued", "event_id": event.event_id}

    except Exception as e:
        logging.error(f"Failed to queue event {event.event_id}: {str(e)}")
        raise HTTPException(status_code=500, detail="Failed to enqueue event")


app.include_router(router)