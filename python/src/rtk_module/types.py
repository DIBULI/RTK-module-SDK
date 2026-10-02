from dataclasses import dataclass, field
from enum import IntEnum
from typing import Optional


class ErrorCode(IntEnum):
    INVALID_ARGUMENT = 1
    NO_DEVICE = 2
    BUSY = 3
    USB = 4
    PROTOCOL = 5
    UNSUPPORTED = 6
    CLOSED = 7
    UNCERTAIN = 8


class Error(RuntimeError):
    def __init__(self, code: int, message: str):
        self.code = ErrorCode(code)
        super().__init__(message)


class Component(IntEnum):
    BOOTLOADER = 1
    APPLICATION = 2


class CommunicationMode(IntEnum):
    SINGLE_WIRE = 0
    USB = 1


@dataclass(frozen=True)
class CommunicationStatus:
    active: int
    target: int
    pa2_baud: int
    nominal_rmc_hz: int
    switches: int
    rmc_queued: int
    rmc_dropped: int
    usb_sof_age_ms: Optional[int]


class PositioningState(IntEnum):
    UNKNOWN = 0
    STARTING = 1
    RUNNING = 2
    STOPPING = 3
    STOPPED = 4
    ERROR = 5


@dataclass(frozen=True)
class PositioningStatus:
    state: int
    error: int
    corrections_allowed: bool
    gnss_ready: bool
    requested_enabled: bool
    managed: bool
    cors_configured_enabled: bool
    generation: int
    cors_generation: int
    uptime_ms: int

    @property
    def uptime_seconds(self) -> float:
        return self.uptime_ms / 1000.0


@dataclass(frozen=True)
class DeviceInfo:
    serial: str
    bus: int
    address: int


@dataclass(frozen=True)
class Version:
    component: int
    major: int
    minor: int
    patch: int
    diagnostic: bool


@dataclass(frozen=True)
class GnssVersion:
    valid: bool
    receiver_fresh: bool
    received_uptime_ms: int
    receiver_age_ms: Optional[int]
    model: str
    firmware: str


@dataclass(frozen=True)
class Status:
    gnss_detected: bool
    nmea_fresh: bool
    modem_detected: bool
    pdp_active: bool
    tcp_connected: bool
    ntrip_accepted: bool
    configured: bool
    cors_enabled: bool
    sim: int
    pin: int
    registration: int
    fix_quality: int
    satellites: int
    error: int
    rtcm_format: int
    phase: int
    command: int
    port: int
    led_pattern: int
    ip: str
    uptime_ms: int
    generation: int
    gnss_age_ms: Optional[int]
    nmea_age_ms: Optional[int]
    rtcm_age_ms: Optional[int]
    gnss_bytes: int
    nmea_frames: int
    nmea_bad: int
    network_bytes: int
    rtcm_frames: int
    rtcm_crc_errors: int
    gnss_queued_bytes: int
    gnss_tx_drops: int
    gnss_upstream_drops: int
    uart_errors: int
    reconnects: int
    config_applied: int
    gnss_sent_bytes: int

    @property
    def uptime_seconds(self) -> float:
        """STM32 uptime, not UTC; the uint32 millisecond counter wraps at ~49.7 days."""
        return self.uptime_ms / 1000.0


@dataclass(frozen=True)
class PublicCorsConfig:
    enabled: bool
    credentials_present: bool
    generation: int
    ip: str
    port: int
    mountpoint: str
    username: str


@dataclass
class CorsConfig:
    ip: str
    port: int
    mountpoint: str
    username: str
    password: str = field(repr=False)


@dataclass(frozen=True)
class GnssInit:
    state: int
    error: int
    commands: int
    failures: int
    gga_count: int
    rmc_count: int
    gga_period_ms: int
    rmc_period_ms: int
    gnss_baud: int
    modem_baud: int


@dataclass(frozen=True)
class UsbStats:
    session: int
    gnss_dropped_bytes: int
    rtcm_dropped_bytes: int
    gnss_uart_gaps: int
    gnss_queued: int
    rtcm_queued: int


@dataclass(frozen=True)
class Position:
    utc: str
    solution: str
    quality: int
    satellites: int
    latitude_deg: Optional[float]
    longitude_deg: Optional[float]
    altitude_msl_m: Optional[float]
    geoid_separation_m: Optional[float]
    ellipsoid_height_m: Optional[float]
    hdop: Optional[float]
    differential_age_s: Optional[float]
    station_id: str


@dataclass(frozen=True)
class Event:
    type: str
    uptime_ms: int
    channel: int
    raw: bytes = b""
    sentence: str = ""
    checksum_valid: bool = False
    reason: str = ""
    expected_sequence: Optional[int] = None
    received_sequence: Optional[int] = None
    position: Optional[Position] = None
    status: Optional[Status] = None
    cors_config: Optional[PublicCorsConfig] = None
    usb_stats: Optional[UsbStats] = None
    gnss_init: Optional[GnssInit] = None
    version: Optional[Version] = None

    @classmethod
    def _decode(cls, values):
        values = dict(values)
        if "raw_hex" in values:
            values["raw"] = bytes.fromhex(values.pop("raw_hex"))
        for name, kind in (("position", Position), ("status", Status),
                           ("cors_config", PublicCorsConfig), ("usb_stats", UsbStats),
                           ("gnss_init", GnssInit), ("version", Version)):
            if name in values:
                values[name] = kind(**values[name])
        return cls(**values)
