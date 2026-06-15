"""Two ad sets: one still grinding through the learning phase, one that exited."""

from meta_learning_phase_tracker import LearningPhaseTracker

# Ad set A: launched recently, ~4 conversions/day, not yet at 50.
ad_set_a = [
    {"date": "2026-06-08", "conversions": 3, "spend": 60.0, "ad_set_id": "A"},
    {"date": "2026-06-09", "conversions": 4, "spend": 65.0, "ad_set_id": "A"},
    {"date": "2026-06-10", "conversions": 5, "spend": 70.0, "ad_set_id": "A"},
    {"date": "2026-06-11", "conversions": 4, "spend": 68.0, "ad_set_id": "A"},
    {"date": "2026-06-12", "conversions": 6, "spend": 72.0, "ad_set_id": "A"},
    {"date": "2026-06-13", "conversions": 5, "spend": 71.0, "ad_set_id": "A"},
    {"date": "2026-06-14", "conversions": 6, "spend": 75.0, "ad_set_id": "A"},
]

# Ad set B: matured weeks ago, comfortably past 50 conversions.
ad_set_b = [
    {"date": "2026-06-01", "conversions": 8, "spend": 90.0, "ad_set_id": "B"},
    {"date": "2026-06-02", "conversions": 9, "spend": 92.0, "ad_set_id": "B"},
    {"date": "2026-06-03", "conversions": 10, "spend": 95.0, "ad_set_id": "B"},
    {"date": "2026-06-04", "conversions": 11, "spend": 96.0, "ad_set_id": "B"},
    {"date": "2026-06-05", "conversions": 9, "spend": 94.0, "ad_set_id": "B"},
    {"date": "2026-06-06", "conversions": 10, "spend": 95.0, "ad_set_id": "B"},
]

tracker = LearningPhaseTracker()

for label, data in [("Ad set A", ad_set_a), ("Ad set B", ad_set_b)]:
    r = tracker.track(data)
    print(f"\n{label} ({r['ad_set_id']}):")
    print(f"  status               : {r['status']}")
    print(f"  conversions_so_far   : {r['conversions_so_far']}")
    print(f"  conversions_needed   : {r['conversions_needed']}")
    print(f"  velocity (conv/day)  : {r['conversion_velocity_per_day']}")
    print(f"  learning_debt_usd    : ${r['learning_debt_usd']}")
    print(f"  projected_exit_date  : {r['projected_exit_date']}")
