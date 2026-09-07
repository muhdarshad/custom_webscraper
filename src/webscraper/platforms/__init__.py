"""Platform scrapers for different career site platforms."""

from .workday import WorkdayPlatform
from .mercedes import MercedesPlatform
from .siemens import SiemensEnergyPlatform
from .lufthansa import LufthansaPlatform
from .alten import AltenPlatform
from .bmw import BMWPlatform
from .rolls_royce import RollsRoycePlatform
from .bosch import BoschPlatform

PLATFORMS = {
    "workday": WorkdayPlatform(),
    "mercedes_successfactors": MercedesPlatform(),
    "siemens_energy": SiemensEnergyPlatform(),
    "lufthansa": LufthansaPlatform(),
    "alten": AltenPlatform(),
    "bmw": BMWPlatform(),
    "rolls_royce": RollsRoycePlatform(),
    "bosch": BoschPlatform(),
}


def get_platform(platform_name: str):
    """Get platform scraper by name."""
    return PLATFORMS.get(platform_name)
