# run_worker.py
from src.ingestion.worker_factory import get_worker_instance

if __name__ == "__main__":
    worker = get_worker_instance()
    worker.run()