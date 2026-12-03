"""Constants for the Coop Månadsbonus integration."""

from logging import Logger, getLogger

LOGGER: Logger = getLogger(__package__)

DOMAIN = "coop_bonus"
MANUFACTURER = "Coop"
MODEL = "Månadsbonus"
DEFAULT_UPDATE_HOURS = 6
CONF_UPDATE_HOURS = "update_hours"
