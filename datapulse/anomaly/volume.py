from statistics import median
from typing import Sequence


def detect_volume_anomaly(
    current: int,
    history: Sequence[int],
    min_observations: int = 3,
    relative_threshold: float = 0.5,
    mad_multiplier: float = 6.0,
) -> dict:
    values = [int(value) for value in history if value is not None]
    if len(values) < min_observations:
        return {
            "status": "LEARNING",
            "baseline": median(values) if values else None,
            "message": f"Building baseline: {len(values)}/{min_observations} observations.",
        }
    baseline = median(values)
    mad = median([abs(value - baseline) for value in values])
    deviation = abs(current - baseline)
    pct = deviation / abs(baseline) if baseline else (0.0 if current == 0 else float("inf"))
    robust_limit = mad_multiplier * 1.4826 * mad
    if mad == 0:
        robust_limit = max(abs(baseline) * relative_threshold, 1.0)
    anomalous = deviation > robust_limit and pct >= relative_threshold
    pct_label = "infinite" if pct == float("inf") else f"{pct:.1%}"
    return {
        "status": "ANOMALOUS" if anomalous else "NORMAL",
        "baseline": baseline,
        "mad": mad,
        "current": current,
        "absolute_change": current - baseline,
        "relative_change": pct,
        "message": (
            f"Current row count {current}; historical median {baseline}; "
            f"change {current - baseline} ({pct_label})."
        ),
    }
