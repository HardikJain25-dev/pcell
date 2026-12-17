import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.services.statistics import get_course_statistics


result = get_course_statistics(
    academic_year_id=1,
    dataset_id=2,
)

print("\n2025-26 COURSE STATISTICS")
print("=" * 70)

for course in result:
    print(
        f"{course['course_name']}: "
        f"{course['total_opportunities']} opportunities | "
        f"{course['placements']} placements | "
        f"{course['internships']} internships | "
        f"{course['unique_students']} students | "
        f"{course['unique_companies']} companies"
    )