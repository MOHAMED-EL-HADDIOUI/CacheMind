"""
Example 5: Evaluation Pipeline with EvalForge

Evaluate model quality before and after prompt changes.
"""
import httpx

EVALFORGE_URL = "http://localhost:8002"


def evaluate_model(model: str, dataset: str, metrics: list[str]) -> dict:
    response = httpx.post(
        f"{EVALFORGE_URL}/v1/evaluate",
        json={
            "model": model,
            "dataset_name": dataset,
            "metrics": metrics,
        },
        timeout=30.0,
    )
    return response.json()


def main():
    # Evaluate GPT-4
    print("Evaluating GPT-4...")
    result = evaluate_model("gpt-4", "qa_sample", ["accuracy", "f1"])
    print(f"  Accuracy: {result['accuracy']}%")
    print(f"  Metrics: {result['metric_scores']}")

    # Evaluate GPT-3.5
    print("\nEvaluating GPT-3.5-turbo...")
    result = evaluate_model("gpt-3.5-turbo", "qa_sample", ["accuracy", "f1"])
    print(f"  Accuracy: {result['accuracy']}%")
    print(f"  Metrics: {result['metric_scores']}")

    # Check leaderboard
    print("\nLeaderboard:")
    lb = httpx.get(f"{EVALFORGE_URL}/v1/leaderboard").json()
    for i, entry in enumerate(lb, 1):
        print(f"  {i}. {entry['model']}: {entry['accuracy']}%")


if __name__ == "__main__":
    main()
