"""DAWN aggregate disease surveillance and early-warning toolkit."""

__version__ = "1.0.0"

from .engine import analyze
from .io import InputDataError, read_observations, write_reports
from .models import Observation, SurveillanceConfig, SurveillanceSignal

__all__ = [
    "InputDataError",
    "Observation",
    "SurveillanceConfig",
    "SurveillanceSignal",
    "analyze",
    "read_observations",
    "write_reports",
]
