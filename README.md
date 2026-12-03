# Coop Månadsbonus

Home Assistant sensors for Ditt Coop. Reads this month's qualifying spend from coop.se and compares it to the Månadsbonus steps. Needs Home Assistant 2026.11.2 or newer.

One device per Coop account:

| Entity                      | Source                                                   |
| --------------------------- | -------------------------------------------------------- |
| `sensor.coop_spend`         | Qualifying spend this month                              |
| `sensor.coop_spend_to_next` | Spend left to the next bonus step                        |
| `sensor.coop_current_bonus` | Bonus the current step pays                              |
| `sensor.coop_next_bonus`    | Bonus the next step pays                                 |
| `button.coop_update_data`   | Diagnostic. Refreshes now, before an automation speaks   |

Unofficial. The login flow is reverse engineered from coop.se and can break when Coop changes the site.

[![Open your Home Assistant instance and open a repository in the Marketplace.](https://my.home-assistant.io/badges/marketplace_repository.svg)](https://my.home-assistant.io/redirect/marketplace_repository/?owner=Gyran&repository=hass_coop-bonus&category=integration)
[![Open your Home Assistant instance and start setting up a new integration.](https://my.home-assistant.io/badges/config_flow_start.svg)](https://my.home-assistant.io/redirect/config_flow_start/?domain=coop_bonus)

<!-- ha-marketplace:exclude-start -->
## Install (Marketplace)

Not in the default catalog. Add as a **custom repository**.

1. Settings → Marketplace → Add from link → `https://github.com/Gyran/hass_coop-bonus` (or the Marketplace badge above).
2. Install **Coop Månadsbonus**.
3. Settings → Devices & services → Add integration → **Coop Månadsbonus** (or the setup badge above).

## Install (manual)

Copy [`custom_components/coop_bonus`](custom_components/coop_bonus) into your HA `config/custom_components/`, restart, then add **Coop Månadsbonus** via the UI.
<!-- ha-marketplace:exclude-end -->

## Configuration

| Field                | Notes                                                        |
| -------------------- | ------------------------------------------------------------ |
| Email / password     | The coop.se email login. BankID cannot run on a timer        |
| Hours between updates| Option, default 6 (1 to 24)                                  |

The password stays in the Home Assistant config entry. A rejected login starts reauthentication. Diagnostics redact the email and password.

## Local development

Needs [uv](https://docs.astral.sh/uv/) (`brew install uv`).

```bash
scripts/setup      # .venv-ha (Home Assistant + ruff)
scripts/develop    # run Home Assistant locally
scripts/lint       # ruff, fixes in place (--check for CI)
scripts/test       # pytest in .venv-test
```

Do not commit a `.env` file.

## License

MIT, see [LICENSE](LICENSE).
