import math
from datetime import date, timedelta
from app.config import SM2_QUALITY_MAP, MINIMUM_EF, DEFAULT_EF, LEARNED_THRESHOLD_DAYS


def sm2_calculate(quality: int, ef: float | None = None,
                  interval: int | None = None, reps: int | None = None) -> dict:
    """Run one SM-2 iteration.

    Args:
        quality: 1-4 (Again/Hard/Good/Easy)
        ef: current easiness factor (default 2.5 for new words)
        interval: current interval in days (0 for first encounter)
        reps: current consecutive-correct count (0 for first encounter)

    Returns:
        dict with: easiness_factor, interval_days, repetitions,
                   next_review_date (ISO str), is_learned (bool)
    """
    if ef is None:
        ef = DEFAULT_EF
    if interval is None:
        interval = 0
    if reps is None:
        reps = 0

    q = SM2_QUALITY_MAP.get(quality, 0)

    delta = 0.1 - (5.0 - q) * (0.08 + (5.0 - q) * 0.02)
    new_ef = max(MINIMUM_EF, ef + delta)

    if q < 3:
        new_reps = 0
        new_interval = 1
    else:
        new_reps = reps + 1
        if new_reps == 1:
            new_interval = 1
        elif new_reps == 2:
            new_interval = 6
        else:
            new_interval = round(interval * new_ef)

    new_interval = max(1, min(365, new_interval))

    if new_reps == 0 and reps == 0 and q < 3:
        next_date = date.today() + timedelta(days=1)
    else:
        next_date = date.today() + timedelta(days=new_interval)

    return {
        "easiness_factor": round(new_ef, 2),
        "interval_days": new_interval,
        "repetitions": new_reps,
        "next_review_date": next_date.isoformat(),
        "is_learned": new_interval > LEARNED_THRESHOLD_DAYS,
    }
