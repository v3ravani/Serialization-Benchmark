"""
Network simulation profiles and Windows network controller modules.
"""

from src.network.controller import (
    NetworkController,
    SimulationOverhead,
    get_controller,
)
from src.network.profiles import (
    FAST,
    MODERATE,
    PROFILE_ORDER,
    PROFILES,
    SLOW,
    VERY_SLOW,
    NetworkProfile,
    get_profile,
    list_profiles,
)

__all__ = [
    "FAST",
    "MODERATE",
    "PROFILES",
    "PROFILE_ORDER",
    "SLOW",
    "VERY_SLOW",
    # Controller
    "NetworkController",
    # Profiles
    "NetworkProfile",
    "SimulationOverhead",
    "get_controller",
    "get_profile",
    "list_profiles",
]
