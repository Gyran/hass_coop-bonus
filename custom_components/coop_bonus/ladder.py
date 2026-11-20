"""Ditt Coop Månadsbonus steps.

Published steps stop at 18 000 kr → 700 kr. Coop says the ladder continues
toward 50 000 kr and, from 8 000 upward, each extra 2 000 kr of spend adds
100 kr of bonus. The tail uses that pattern. It is an inference.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime

PUBLISHED: tuple[tuple[int, int], ...] = (
    (1_000, 10),
    (2_000, 30),
    (4_000, 60),
    (6_000, 100),
    (8_000, 200),
    (10_000, 300),
    (12_000, 400),
    (14_000, 500),
    (16_000, 600),
    (18_000, 700),
)
CAP_SPEND = 50_000
TAIL_STEP = 2_000
TAIL_BONUS = 100


def build_steps() -> tuple[tuple[int, int], ...]:
    """Return (spend threshold, bonus in kr) through the 50 000 cap."""
    steps = list(PUBLISHED)
    spend = PUBLISHED[-1][0] + TAIL_STEP
    bonus = PUBLISHED[-1][1] + TAIL_BONUS
    while spend <= CAP_SPEND:
        steps.append((spend, bonus))
        spend += TAIL_STEP
        bonus += TAIL_BONUS
    return tuple(steps)


STEPS = build_steps()


@dataclass(frozen=True)
class LadderPosition:
    """Where a month's qualifying spend sits on the ladder."""

    spend: float
    current_bonus: int
    next_spend: int | None
    next_bonus: int | None
    spend_to_next: float


def position(spend: float) -> LadderPosition:
    """Map qualifying spend to the current step and the next one.

    A spend that lands exactly on a step has reached that step. The next
    step is the following threshold, so 2 000 kr of spend still has 2 000 kr to go
    before 4 000 kr.
    """
    amount = max(0.0, float(spend))
    current_bonus = 0
    next_spend: int | None = None
    next_bonus: int | None = None
    for threshold, bonus in STEPS:
        if amount + 1e-9 >= threshold:
            current_bonus = bonus
            continue
        next_spend = threshold
        next_bonus = bonus
        break
    if next_spend is None:
        gap = 0.0
    else:
        gap = round(next_spend - amount, 2)
    return LadderPosition(
        spend=amount,
        current_bonus=current_bonus,
        next_spend=next_spend,
        next_bonus=next_bonus,
        spend_to_next=gap,
    )


def bonuses_match(expected: int, api_bonus: float | None) -> bool:
    """True when Coop's check matches the hardcoded step."""
    actual = 0 if api_bonus is None else int(api_bonus)
    return actual == expected


def days_until_reset(now: datetime) -> int:
    """Days from `now` until the 1st, when Coop zeroes the month."""
    if now.month == 12:
        reset = datetime(now.year + 1, 1, 1, tzinfo=now.tzinfo)
    else:
        reset = datetime(now.year, now.month + 1, 1, tzinfo=now.tzinfo)
    return (reset.date() - now.date()).days
