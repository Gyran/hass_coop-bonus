# ruff: noqa: T201, INP001, E501, D103
"""Run the integration client once. Prints bonus figures, never the login."""

from __future__ import annotations

import asyncio
import sys
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "custom_components"))

from coop_bonus.api import CoopApiClient, new_session  # noqa: E402
from coop_bonus.ladder import bonuses_match, days_until_reset, position  # noqa: E402


def load_env(path: Path) -> dict[str, str]:
    values: dict[str, str] = {}
    for raw in path.read_text().splitlines():
        line = raw.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        value = value.strip()
        if len(value) >= 2 and value[0] == value[-1] and value[0] in "\"'":
            value = value[1:-1]
        values[key.strip()] = value
    return values


async def main() -> None:
    env = load_env(ROOT / ".env")
    email = env.get("EMAIL") or ""
    password = env.get("PASSWORD") or ""
    if not email or not password:
        raise SystemExit("EMAIL and PASSWORD missing from .env")
    session = new_session()
    try:
        earnings = await CoopApiClient(email, password, session).monthly_earnings()
    finally:
        await session.close()
    spot = position(earnings.points)
    print(f"period {earnings.period}")
    print(f"spend {earnings.points:g} kr")
    print(f"current bonus {spot.current_bonus} kr")
    print(f"api bonus {earnings.bonus_kr} kr")
    print(f"match {bonuses_match(spot.current_bonus, earnings.bonus_kr)}")
    if spot.next_spend is None:
        print("next step none")
    else:
        print(f"next {spot.next_spend} kr -> {spot.next_bonus} kr")
        print(f"left {spot.spend_to_next:g} kr")
    print(
        f"days until reset {days_until_reset(datetime.now(ZoneInfo('Europe/Stockholm')))}"
    )


if __name__ == "__main__":
    asyncio.run(main())
