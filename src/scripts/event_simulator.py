# scripts/event_simulator.py
import time
import requests
import logging

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
logger = logging.getLogger("Simulator")

WEBHOOK_URL = "http://localhost:8080/webhook/event"

# Simulated incident story line
SCENARIOS = [
    {
        "event_id": "PR-101",
        "source": "github",
        "author": "sarah_dev",
        "content": "Merged PR #101: Refactored auth-service JWT validation logic to support multi-tenant claims.",
        "timestamp": "2026-08-06T01:00:00Z"
    },
    {
        "event_id": "SLACK-202",
        "source": "slack",
        "author": "sarah_dev",
        "content": "Pushed auth-service v2.4.0 to production. Payment-service depends on auth-service for bearer token verification.",
        "timestamp": "2026-08-06T01:05:00Z"
    },
    {
        "event_id": "PAGERDUTY-303",
        "source": "pagerduty",
        "author": "alert-bot",
        "content": "ALERT: payment-service throwing 500 errors. High failure rate detected in endpoint /api/v1/charge.",
        "timestamp": "2026-08-06T01:10:00Z"
    },
    {
        "event_id": "SLACK-204",
        "source": "slack",
        "author": "alex_sre",
        "content": "Investigating payment-service 500 errors. Token parsing is failing inside auth-service dependency.",
        "timestamp": "2026-08-06T01:12:00Z"
    }
]


def run_simulation(interval_seconds: int = 2):
    logger.info("Starting Synthetic Event Stream Simulator...")
    for event in SCENARIOS:
        try:
            response = requests.post(WEBHOOK_URL, json=event, timeout=5)
            if response.status_code == 202:
                logger.info(f"Successfully posted event [{event['event_id']}] -> Status 202 Queued")
            else:
                logger.error(f"Failed to post event [{event['event_id']}] -> Status {response.status_code}")
        except Exception as e:
            logger.error(f"Connection error posting event: {e}")

        time.sleep(interval_seconds)


if __name__ == "__main__":
    run_simulation()