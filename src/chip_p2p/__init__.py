"""MCU package pinout and P2P comparison engine."""

from .compare import compare_profiles
from .io import load_policy, load_profile

__all__ = ["compare_profiles", "load_policy", "load_profile"]
__version__ = "0.1.0"

