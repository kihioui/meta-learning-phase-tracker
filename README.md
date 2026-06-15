# meta-learning-phase-tracker

**Detects whether a Meta ad set is still stuck in the "learning phase", estimates the extra spend you're burning at inflated learning-phase CPMs, and projects when it will exit.**

```python
from meta_learning_phase_tracker import LearningPhaseTracker

history = [
    {"date": "2026-06-08", "conversions": 3, "spend": 60.0, "ad_set_id": "A"},
    {"date": "2026-06-09", "conversions": 4, "spend": 65.0, "ad_set_id": "A"},
    {"date": "2026-06-10", "conversions": 5, "spend": 70.0, "ad_set_id": "A"},
    {"date": "2026-06-11", "conversions": 4, "spend": 68.0, "ad_set_id": "A"},
    {"date": "2026-06-12", "conversions": 6, "spend": 72.0, "ad_set_id": "A"},
    {"date": "2026-06-13", "conversions": 5, "spend": 71.0, "ad_set_id": "A"},
    {"date": "2026-06-14", "conversions": 6, "spend": 75.0, "ad_set_id": "A"},
]

print(LearningPhaseTracker().track(history))
```

## Sample output

```text
Ad set A (A):
  status               : IN_LEARNING
  conversions_so_far   : 33.0
  conversions_needed   : 17.0
  velocity (conv/day)  : 4.71
  learning_debt_usd    : $121.46
  projected_exit_date  : 2026-06-18
```

The full return value:

```python
{
    "ad_set_id": "A",
    "status": "IN_LEARNING",
    "conversions_so_far": 33.0,
    "conversions_needed": 17.0,
    "conversion_velocity_per_day": 4.71,
    "learning_debt_usd": 121.46,
    "projected_exit_date": "2026-06-18",
}
```

## Background: why the learning phase matters

When you launch or significantly edit a Meta ad set, delivery enters a **learning phase**. Meta's optimizer needs roughly **50 conversions** in a short window to stabilize. Until then, CPMs are higher and performance is volatile — so the early days of every ad set carry a hidden tax. This tool makes that tax visible.

## How it works

1. **Cumulative conversions since the last edit.** Conversions are summed from the start of the window — or from the most recent row flagged with `edit: True`, since a significant edit restarts learning.
2. **Status.** `< 80%` of the threshold → **IN_LEARNING**; `80–100%` → **EXITING**; `≥ 50` → **STABLE**. (Both the `50` threshold and the `0.8` exiting fraction are configurable.)
3. **Conversion velocity.** The average conversions/day over the recent window, used to project the exit.
4. **Projected exit date.** `conversions_needed ÷ velocity` days added to the last date. If there's no conversion momentum, no date is projected.
5. **Learning debt.** Spend on days the ad set was still below threshold is the "learning-phase spend". Assuming those CPMs ran `cpm_inflation` higher (default 20%), paying `(1 + inflation)×` for the same impressions wastes a fraction `inflation / (1 + inflation)` of that spend. For ad sets still learning, projected remaining learning spend (velocity × days-to-exit) is included so you see the *total* expected cost of getting out.

## Interpreting the status

| Status | Conversions | Meaning | Action |
|--------|-------------|---------|--------|
| **IN_LEARNING** | `< 40` | Still volatile, CPMs inflated | Don't edit — edits reset the clock. Feed it conversions. |
| **EXITING** | `40 – 49` | Almost stabilized | Hold steady; exit is near |
| **STABLE** | `≥ 50` | Learning complete | Safe to scale and optimize |

`learning_debt_usd` is the estimated dollars lost to inflated CPMs — useful for deciding whether to consolidate ad sets (fewer learning phases = less debt).

## Multiple ad sets

```python
tracker = LearningPhaseTracker()
results = tracker.track_all(mixed_history)  # {ad_set_id: result, ...}
```

## Install & run

```bash
pip install -r requirements.txt
PYTHONPATH=. python example.py
```

---

Built by Otmane Kihi — [github.com/kihioui](https://github.com/kihioui)
