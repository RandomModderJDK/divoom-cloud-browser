import threading

import voluptuous as vol
from homeassistant.core import HomeAssistant
from homeassistant.config_entries import ConfigEntry
from homeassistant.helpers import config_validation as cv
from homeassistant.helpers.typing import ConfigType

DOMAIN = "divoom_cloud_browser"

CONFIG_SCHEMA = vol.Schema(
    {
        DOMAIN: vol.Schema(
            {
                vol.Required("media_directory", default="pixelart"): cv.string,
            }
        )
    },
    extra=vol.ALLOW_EXTRA,
)

from backend_server import app

THREAD = threading.Thread(target=app.run, args={"use_reloader":False, "debug":True}, daemon=True)

def setup(hass: HomeAssistant, config: ConfigType) -> bool:
    """Set up Divoom from a config."""

    hass.data.setdefault(DOMAIN, {})
    THREAD.start()

    # Return boolean to indicate that initialization was successful.
    return True


#async def async_setup(hass, config):

    # Return boolean to indicate that initialization was successful.
    #return True