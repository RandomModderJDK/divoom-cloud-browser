# hass-divoom-cloud-browser - browse the (old) divoom cloud via a website and directly add media to a folder on the server
# Copyright (C) 2025  RandomModderJDK
#
# This program is free software: you can redistribute it and/or modify
# it under the terms of the GNU Affero General Public License as
# published by the Free Software Foundation, either version 3 of the
# License, or (at your option) any later version.
#
# This program is distributed in the hope that it will be useful,
# but WITHOUT ANY WARRANTY; without even the implied warranty of
# MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE.  See the
# GNU Affero General Public License for more details.
#
# You should have received a copy of the GNU Affero General Public License
# along with this program.  If not, see <http://www.gnu.org/licenses/>.

import asyncio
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

from .backend_server import app, test_meta_list_and_export
from waitress import serve
THREAD = threading.Thread(target=serve, args=[app], kwargs={"host":'0.0.0.0', "port":5000, "threads": 8}, daemon=True)

def setup(hass: HomeAssistant, config: ConfigType) -> bool:
    """Set up Divoom from a config."""

    hass.data.setdefault(DOMAIN, {})
    THREAD.start()

    # Return boolean to indicate that initialization was successful.
    return True
def setup_entry(hass: HomeAssistant, config: ConfigEntry) -> bool:
    """Set up config entry"""

    hass.data.setdefault(DOMAIN, {})
    THREAD.start()

    # Return boolean to indicate that initialization was successful.
    return True

def unload_entry(hass: HomeAssistant, config: ConfigEntry) -> bool:
    """Set up config entry"""

    hass.data.setdefault(DOMAIN, {})
    THREAD.start() # TODO: create a real stop method

    # Return boolean to indicate that initialization was successful.
    return True
#if __name__ == '__main__':
#    THREAD.start()
#    threading.Thread(target=asyncio.run, args=[test_meta_list_and_export()], daemon=True).start()

#async def async_setup(hass, config):

    # Return boolean to indicate that initialization was successful.
    #return True