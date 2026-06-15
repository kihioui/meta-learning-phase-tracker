"""Detect whether a Meta ad set is still in the "learning phase" and estimate
what that phase is costing you.

Meta's delivery system needs roughly 50 optimization events (conversions)
within a short window before it "exits learning". Until then CPMs run higher
and results swing around. This module tracks cumulative conversions since the
last significant edit, flags the phase, estimates the extra spend burned at
inflated learning-phase CPMs ("learning debt"), and projects an exit date from
the current conversion velocity.
"""

from __future__ import annotations

import math
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Sequence

import numpy as np

# Meta needs ~50 conversions to exit learning.
LEARNING_THRESHOLD = 50


def _to_date(value) -> datetime:
    if isinstance(value, datetime):
        return value
    if hasattr(value, "isoformat") and not isinstance(value, str):
        return datetime(value.year, value.month, value.day)
    return datetime.fromisoformat(str(value))


class LearningPhaseTracker:
    """Track an ad set's learning-phase status and cost.

    Parameters
    ----------
    threshold:
        Conversions needed to exit learning (default 50).
    exiting_fraction:
        Fraction of the threshold above which the ad set is "EXITING" rather
        than fully IN_LEARNING (default 0.8 -> 40 conversions).
    cpm_inflation:
        Assumed fraction by which learning-phase CPMs exceed stable CPMs, used
        to price the learning debt (default 0.20 = 20% higher).
    velocity_window:
        Most-recent days used to estimate conversion/spend velocity (default 7).
    """

    def __init__(
        self,
        threshold: int = LEARNING_THRESHOLD,
        exiting_fraction: float = 0.8,
        cpm_inflation: float = 0.20,
        velocity_window: int = 7,
    ):
        self.threshold = int(threshold)
        self.exiting_fraction = float(exiting_fraction)
        self.cpm_inflation = float(cpm_inflation)
        self.velocity_window = max(1, int(velocity_window))

    def track(self, history: Sequence[Dict], ad_set_id: Optional[str] = None) -> Dict:
        """Analyze one ad set's daily ``conversions``/``spend`` rows.

        Rows carry ``date``, ``conversions``, ``spend``, ``ad_set_id``. If the
        history contains more than one ad set, pass ``ad_set_id`` to pick one.
        A row may carry a truthy ``edit`` flag to mark a significant edit, which
        resets the learning counter from that day.
        """
        rows = self._select(history, ad_set_id)
        rows = sorted(rows, key=lambda r: _to_date(r["date"]))

        # A significant edit restarts the learning phase: count from the last one.
        start = 0
        for i, r in enumerate(rows):
            if r.get("edit"):
                start = i
        rows = rows[start:]

        conv = np.array([float(r["conversions"]) for r in rows], dtype=float)
        spend = np.array([float(r["spend"]) for r in rows], dtype=float)
        dates = [_to_date(r["date"]) for r in rows]

        conversions_so_far = float(np.sum(conv))
        conversions_needed = max(0.0, self.threshold - conversions_so_far)
        status = self._status(conversions_so_far)

        # Spend incurred on days where the ad set was still below threshold.
        cumulative = np.cumsum(conv) - conv  # conversions *before* each day
        learning_mask = cumulative < self.threshold
        learning_spend_so_far = float(np.sum(spend[learning_mask]))

        # Velocity from the recent window (conversions & spend per day).
        recent_conv = conv[-self.velocity_window :]
        recent_spend = spend[-self.velocity_window :]
        conv_velocity = float(np.mean(recent_conv)) if len(recent_conv) else 0.0
        spend_velocity = float(np.mean(recent_spend)) if len(recent_spend) else 0.0

        projected_exit_date, remaining_days = self._project_exit(
            status, conversions_needed, conv_velocity, dates[-1]
        )

        # Learning debt = the "extra" fraction of learning-phase spend, where
        # paying (1 + inflation)x for the same impressions wastes inflation/(1+inflation).
        projected_remaining_learning_spend = (
            spend_velocity * remaining_days if remaining_days else 0.0
        )
        total_learning_spend = learning_spend_so_far + projected_remaining_learning_spend
        waste_fraction = self.cpm_inflation / (1.0 + self.cpm_inflation)
        learning_debt_usd = round(total_learning_spend * waste_fraction, 2)

        return {
            "ad_set_id": rows[-1].get("ad_set_id"),
            "status": status,
            "conversions_so_far": round(conversions_so_far, 1),
            "conversions_needed": round(conversions_needed, 1),
            "conversion_velocity_per_day": round(conv_velocity, 2),
            "learning_debt_usd": learning_debt_usd,
            "projected_exit_date": projected_exit_date,
        }

    def track_all(self, history: Sequence[Dict]) -> Dict[str, Dict]:
        """Return a result per distinct ad_set_id in the history."""
        ids = []
        for r in history:
            if r.get("ad_set_id") not in ids:
                ids.append(r.get("ad_set_id"))
        return {aid: self.track(history, ad_set_id=aid) for aid in ids}

    # -- internals -------------------------------------------------------

    def _select(self, history: Sequence[Dict], ad_set_id: Optional[str]) -> List[Dict]:
        if not history:
            raise ValueError("history is empty")
        ids = {r.get("ad_set_id") for r in history}
        if ad_set_id is not None:
            rows = [r for r in history if r.get("ad_set_id") == ad_set_id]
            if not rows:
                raise ValueError(f"no rows for ad_set_id={ad_set_id!r}")
            return rows
        if len(ids) > 1:
            raise ValueError(
                f"history contains multiple ad sets {sorted(ids)} — "
                "pass ad_set_id=... or use track_all()"
            )
        return list(history)

    def _status(self, conversions_so_far: float) -> str:
        if conversions_so_far >= self.threshold:
            return "STABLE"
        if conversions_so_far >= self.exiting_fraction * self.threshold:
            return "EXITING"
        return "IN_LEARNING"

    def _project_exit(self, status, conversions_needed, conv_velocity, last_date):
        if status == "STABLE" or conversions_needed <= 0:
            return None, 0.0
        if conv_velocity <= 0:
            return None, 0.0  # no momentum -> can't project an exit
        remaining_days = conversions_needed / conv_velocity
        exit_date = last_date + timedelta(days=math.ceil(remaining_days))
        return exit_date.date().isoformat(), remaining_days


def track_learning_phase(history: Sequence[Dict], ad_set_id: Optional[str] = None, **kwargs) -> Dict:
    """Convenience wrapper around :class:`LearningPhaseTracker`."""
    return LearningPhaseTracker(**kwargs).track(history, ad_set_id=ad_set_id)
