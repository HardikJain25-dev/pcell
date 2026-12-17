import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.services.statistics import generate_verified_metrics
from app.services.statistics_repository import save_statistics


ACADEMIC_YEAR_ID = 1
DATASET_ID = 2


metrics = generate_verified_metrics(
    academic_year_id=ACADEMIC_YEAR_ID,
    dataset_id=DATASET_ID,
)

print("\nSAVING VERIFIED STATISTICS")
print("=" * 70)

print(f"Metrics generated: {len(metrics)}")

inserted = save_statistics(
    academic_year_id=ACADEMIC_YEAR_ID,
    dataset_id=DATASET_ID,
    metrics=metrics,
)

print(f"Metrics saved:     {inserted}")

if inserted != len(metrics):
    raise RuntimeError(
        f"Expected {len(metrics)} saved metrics, "
        f"but saved {inserted}"
    )

print("\n✅ VERIFIED STATISTICS SAVED")