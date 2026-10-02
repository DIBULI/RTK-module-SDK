"""Independent receiver RTK solution; never re-label the GGA-selected solution."""
from dataclasses import dataclass
from typing import Optional
from . import _native
from .types import Position


@dataclass(frozen=True)
class RtkNavigation:
    position: Position
    solution_status: str
    position_type: str
    time_reference: str
    time_status: str
    gps_week: int
    tow_ms: int
    leap_seconds: int
    output_delay_ms: int
    tracked_satellites: int
    utc_unix_ms: Optional[int]
    latitude_sigma_m: Optional[float]
    longitude_sigma_m: Optional[float]
    altitude_sigma_m: Optional[float]
    solution_age_s: Optional[float]
    valid: bool


def parse_rtk_navigation(sentence: str) -> Optional[RtkNavigation]:
    """Parse CRC32-checked ADRNAVA, including native 1-sigma metre estimates.

    For live use additionally check event freshness, solution_age_s and the RTK
    control state; a fresh USB packet alone does not make an old solution fresh.
    """
    if not isinstance(sentence, str):
        raise TypeError("sentence must be str")
    if "\0" in sentence:
        return None
    try:
        wire = sentence.encode("ascii")
    except UnicodeEncodeError:
        return None
    value = _native.query(_native.library(), "parse_rtk_navigation", wire)
    if value is None:
        return None
    value["position"] = Position(**value["position"])
    return RtkNavigation(**value)
