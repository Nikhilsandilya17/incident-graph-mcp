import logging

import redis

from src.queue.base import EventQueue


class RedisEventQueue(EventQueue):

    def __init__(self, host: str = "localhost", port: str = "6379", db: int = 0) -> None:
        self.pool = redis.ConnectionPool(host = host, port = port, db = db, decode_responses = True)

    def get_client(self):
        return redis.Redis(connection_pool=self.pool)

    def enqueue(self, queue_name: str, payload: str) -> bool:
        client = self.get_client()
        try:
            client.lpush(queue_name, payload)
            logging.info(f"[Redis] Enqueued {queue_name}")
            return True
        except redis.exceptions.ConnectionError:
            logging.error(f"[Redis] Connection error: {queue_name}")
            return False
        finally:
            client.close()


