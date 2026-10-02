"""Receiver-native GST error estimates; not a computed confidence score."""
from dataclasses import dataclass
from typing import Optional
from . import _native


@dataclass(frozen=True)
class PositionAccuracy:
    utc: str
    talker: str
    range_rms_m: Optional[float]
    semi_major_sigma_m: Optional[float]
    semi_minor_sigma_m: Optional[float]
    orientation_deg: Optional[float]
    latitude_sigma_m: Optional[float]
    longitude_sigma_m: Optional[float]
    altitude_sigma_m: Optional[float]


def parse_position_accuracy(sentence: str) -> Optional[PositionAccuracy]:
    """Parse checksummed GST. Match its UTC/talker to fresh GGA before use.

    Missing estimates are None; malformed or non-GST sentences return None.
    Standard deviations are metres (1 sigma), not guaranteed actual accuracy.
    """
    if not isinstance(sentence, str):
        raise TypeError("sentence must be str")
    if "\0" in sentence:
        return None
    try:
        wire = sentence.encode("ascii")
    except UnicodeEncodeError:
        return None
    value = _native.query(_native.library(), "parse_position_accuracy", wire)
    return PositionAccuracy(**value) if value is not None else None
