# ruff: noqa: PT009, D101, D102
"""Ladder math. No network."""

from __future__ import annotations

import sys
import unittest
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

sys.path.insert(
    0, str(Path(__file__).resolve().parents[1] / "custom_components" / "coop_bonus")
)

from ladder import (
    CAP_SPEND,
    bonuses_match,
    days_until_reset,
    position,
)

STOCKHOLM = ZoneInfo("Europe/Stockholm")


class LadderTest(unittest.TestCase):
    def test_below_first_step(self) -> None:
        spot = position(0)
        self.assertEqual(spot.current_bonus, 0)
        self.assertEqual(spot.next_spend, 1000)
        self.assertEqual(spot.next_bonus, 10)
        self.assertEqual(spot.spend_to_next, 1000)

        almost = position(999)
        self.assertEqual(almost.current_bonus, 0)
        self.assertEqual(almost.next_spend, 1000)
        self.assertEqual(almost.spend_to_next, 1)

    def test_exact_step_points_at_the_following_one(self) -> None:
        spot = position(2000)
        self.assertEqual(spot.current_bonus, 30)
        self.assertEqual(spot.next_spend, 4000)
        self.assertEqual(spot.next_bonus, 60)
        self.assertEqual(spot.spend_to_next, 2000)

    def test_live_november_figure(self) -> None:
        spot = position(3347)
        self.assertEqual(spot.current_bonus, 30)
        self.assertEqual(spot.next_spend, 4000)
        self.assertEqual(spot.next_bonus, 60)
        self.assertEqual(spot.spend_to_next, 653)
        self.assertTrue(bonuses_match(spot.current_bonus, 30))

    def test_between_published_steps(self) -> None:
        spot = position(3500)
        self.assertEqual(spot.current_bonus, 30)
        self.assertEqual(spot.next_spend, 4000)
        self.assertEqual(spot.spend_to_next, 500)

        eight = position(8000)
        self.assertEqual(eight.current_bonus, 200)
        self.assertEqual(eight.next_spend, 10000)
        self.assertEqual(eight.next_bonus, 300)

    def test_inferred_tail(self) -> None:
        self.assertEqual(position(18000).current_bonus, 700)
        self.assertEqual(position(18000).next_spend, 20000)
        self.assertEqual(position(20000).current_bonus, 800)
        top = position(CAP_SPEND)
        self.assertEqual(top.current_bonus, 2300)
        self.assertIsNone(top.next_spend)
        self.assertEqual(top.spend_to_next, 0)
        above = position(CAP_SPEND + 1)
        self.assertEqual(above.current_bonus, 2300)
        self.assertEqual(above.spend_to_next, 0)

    def test_mismatch(self) -> None:
        self.assertFalse(bonuses_match(30, 60))
        self.assertTrue(bonuses_match(0, None))

    def test_days_until_reset(self) -> None:
        now = datetime(2026, 11, 15, 12, tzinfo=STOCKHOLM)
        self.assertEqual(days_until_reset(now), 16)
        self.assertEqual(days_until_reset(datetime(2026, 11, 30, tzinfo=STOCKHOLM)), 1)


if __name__ == "__main__":
    unittest.main()
