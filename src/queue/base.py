from abc import ABC, abstractmethod


class EventQueue(ABC):
    """Abstract contract for message queue implementations (DIP)."""

    @abstractmethod
    def enqueue(self, queue_name: str, payload: str) -> bool:
        """Pushes a serialized payload onto the queue."""
        pass