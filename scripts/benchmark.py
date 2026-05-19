from pathlib import Path
import sys

# Add the project root directory to the Python path
PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from allocator.algorithms import greedy_allocate, optimal_batch_allocate
from allocator.data import sample_requests, sample_resources


def main() -> None:
    resources = sample_resources()
    requests = sample_requests()

    greedy = greedy_allocate(resources, requests)
    batch = optimal_batch_allocate(resources, requests)

    print("Resource Allocation Benchmark")
    print("=" * 34)
    print(f"Greedy      -> assigned={greedy.metrics['assigned_count']}, score={greedy.metrics['total_score']}, distance={greedy.metrics['total_distance_km']}km")
    print(f"BatchOptimal-> assigned={batch.metrics['assigned_count']}, score={batch.metrics['total_score']}, distance={batch.metrics['total_distance_km']}km")


if __name__ == "__main__":
    main()
