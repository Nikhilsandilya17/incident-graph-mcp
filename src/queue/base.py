from abc import ABC, abstractmethod
from typing import Optional


class EventQueue(ABC):
    """Abstract contract for message queue implementations (DIP)."""

    @abstractmethod
    def enqueue(self, queue_name: str, payload: str) -> bool:
        """Pushes a serialized payload onto the queue."""
        pass

    @abstractmethod
    def dequeue(self, queue_name: str, timeout: int = 2) -> Optional[str]:
        """Blocking pop of a payload from the queue. Returns None on timeout."""
        pass