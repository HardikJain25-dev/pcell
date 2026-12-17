import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.services.statistics import generate_verified_metrics


metrics = generate_verified_metrics(
    academic_year_id=1,
    dataset_id=2,
)

print("\nGENERATED VERIFIED METRICS")
print("=" * 70)

print(f"Total metrics generated: {len(metrics)}")

print("\nOVERALL")
print("-" * 70)

for metric in metrics:
    if metric["scope_type"] == "overall":
        print(
            f"{metric['metric_key']}: "
            f"{metric['metric_value']}"
        )

print("\nFINANCIAL")
print("-" * 70)

for metric in metrics:
    if metric["scope_type"] == "financial":
        print(
            f"{metric['metric_key']}: "
            f"{metric['metric_text']}"
        )