"""Receiver dual-antenna heading; caller must discard stale results and stream gaps."""
from dataclasses import dataclass
from typing import Optional
from . import _native

@dataclass(frozen=True)
class GnssCapabilities:
    identity_valid: bool
    receiver_fresh: bool
    dual_antenna_heading: bool

@dataclass(frozen=True)
class Heading:
    solution_status: str
    position_type: str
    time_reference: str
    time_status: str
    gps_week: int
    tow_ms: int
    leap_seconds: int
    output_delay_ms: int
    tracked_satellites: int
    used_satellites: int
    utc_unix_ms: Optional[int]
    heading_deg: Optional[float]
    pitch_deg: Optional[float]
    baseline_m: Optional[float]
    heading_sigma_deg: Optional[float]
    pitch_sigma_deg: Optional[float]
    valid: bool
    fixed: bool

def parse_heading(sentence: str) -> Optional[Heading]:
    if not isinstance(sentence, str):
        raise TypeError("sentence must be str")
    if "\0" in sentence:
        return None
    try:
        wire = sentence.encode("ascii")
    except UnicodeEncodeError:
        return None
    value = _native.query(_native.library(), "parse_heading", wire)
    return Heading(**value) if value is not None else None
