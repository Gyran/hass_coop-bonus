# Coop Månadsbonus

Home Assistant sensors for Ditt Coop. Reads this month's qualifying spend from coop.se and compares it to the Månadsbonus steps. Needs Home Assistant 2026.11.2 or newer.

Sensors:

- `sensor.coop_spend`
- `sensor.coop_spend_to_next`
- `sensor.coop_current_bonus`
- `sensor.coop_next_bonus`

A diagnostic "Update data" button refreshes before an automation speaks. The account is an email login. BankID cannot run on a timer.

## Install

Repository: https://github.com/Gyran/hass_coop-bonus

Add that URL as a custom repository, category Integration. Not the default catalog. Settings, Marketplace in Home Assistant 2026.11.2 and newer. HACS, Custom repositories in older versions.

Then add the Coop Månadsbonus integration and enter the email and password. The password stays in the Home Assistant config entry. Do not commit a `.env` file.

<!-- ha-marketplace:exclude-start -->

[![Open your Home Assistant instance and start setting up a new integration.](https://my.home-assistant.io/badges/config_flow_start.svg)](https://my.home-assistant.io/redirect/config_flow_start/?domain=coop_bonus)

## Test

```bash
scripts/setup      # .venv-ha (Home Assistant + ruff)
scripts/develop    # run Home Assistant locally
scripts/lint       # ruff, fixes in place (--check for CI)
scripts/test       # pytest in .venv-test
```

<!-- ha-marketplace:exclude-end -->
