"""Platform scrapers for different career site platforms."""

from .workday import WorkdayPlatform
from .mercedes import MercedesPlatform
from .siemens import SiemensEnergyPlatform

PLATFORMS = {
    "workday": WorkdayPlatform(),
    "mercedes_successfactors": MercedesPlatform(),
    "siemens_energy": SiemensEnergyPlatform(),
}


def get_platform(platform_name: str):
    """Get platform scraper by name."""
    return PLATFORMS.get(platform_name)