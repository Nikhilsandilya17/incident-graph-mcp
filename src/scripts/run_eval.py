# scripts/run_eval.py
import logging
from src.eval.evaluator import IncidentRetrievalEvaluator

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")

# SRE Incident Evaluation Benchmark Dataset
GOLDEN_TEST_SET = [
    {
        "question": "Why is payment-service throwing 500 errors during charge API calls?",
        "entity_id": "payment-service",
        "ground_truth": "auth-service v2.4.0 refactored JWT validation, breaking bearer token verification in payment-service."
    },
    {
        "question": "Which engineer merged changes affecting auth-service?",
        "entity_id": "auth-service",
        "ground_truth": "sarah_dev merged PR #101 updating auth-service JWT validation."
    }
]

if __name__ == "__main__":
    evaluator = IncidentRetrievalEvaluator()
    metrics = evaluator.run_benchmark(GOLDEN_TEST_SET)

    print("\n=================================================")
    print("      SENTINEL PLATFORM RAGAS BENCHMARK RESULTS   ")
    print("=================================================")
    for metric, score in metrics.items():
        print(f"  {metric}: {score:.4f}")
    print("=================================================\n")
    