import ctypes as C
from typing import List
from . import _native
from .types import (Component, CorsConfig, DeviceInfo, Error, ErrorCode, Event,
                    CommunicationMode, CommunicationStatus, GnssInit, GnssVersion, PositioningStatus, PublicCorsConfig, Status, Version)


def _uint(value, minimum, maximum, name):
    if type(value) is not int or not minimum <= value <= maximum:
        raise Error(ErrorCode.INVALID_ARGUMENT, f"{name} must be an integer in {minimum}..{maximum}")
    return value


def _text(value):
    if not isinstance(value, str) or "\0" in value:
        raise Error(ErrorCode.INVALID_ARGUMENT, "Expected NUL-free ASCII string")
    try:
        return value.encode("ascii")
    except UnicodeEncodeError:
        raise Error(ErrorCode.INVALID_ARGUMENT, "Expected ASCII string") from None


class Client:
    """Synchronous single-owner client. Use with/close; not thread-safe."""
    def __init__(self, serial: str, bus: int = 0, address: int = 0):
        self._handle = C.c_void_p()
        self._lib = _native.library()
        _native.check(self._lib, self._lib.rtk_module_open(
            _text(serial), _uint(bus, 0, 255, "bus"), _uint(address, 0, 127, "address"), C.byref(self._handle)))

    @staticmethod
    def list_devices() -> List[DeviceInfo]:
        lib = _native.library()
        return [DeviceInfo(**v) for v in _native.query(lib, "list")]

    def close(self):
        if getattr(self, "_handle", None) and getattr(self, "_lib", None):
            self._lib.rtk_module_destroy(self._handle)
            self._handle = C.c_void_p()

    def __enter__(self):
        if not self._handle:
            raise Error(ErrorCode.CLOSED, "Client is closed")
        return self

    def __exit__(self, *args):
        self.close()

    def __del__(self):
        self.close()

    def get_version(self, component: Component = Component.APPLICATION) -> Version:
        if component not in (Component.APPLICATION, Component.BOOTLOADER):
            raise Error(ErrorCode.INVALID_ARGUMENT, "Invalid component")
        return Version(**_native.query(self._lib, "get", self._handle, 1, int(component)))

    def get_status(self) -> Status:
        return Status(**_native.query(self._lib, "get", self._handle, 2, 0))

    def get_cors_config(self) -> PublicCorsConfig:
        return PublicCorsConfig(**_native.query(self._lib, "get", self._handle, 3, 0))

    def get_gnss_init(self) -> GnssInit:
        return GnssInit(**_native.query(self._lib, "get", self._handle, 4, 0))

    def get_gnss_capabilities(self):
        from .heading import GnssCapabilities
        return GnssCapabilities(**_native.query(self._lib, "get", self._handle, 8, 0))

    def get_gnss_version(self) -> GnssVersion:
        """Cached receiver identity (firmware 0.2.5+); no UART/configuration writes."""
        return GnssVersion(**_native.query(self._lib, "get", self._handle, 7, 0))

    def configure_cors(self, config: CorsConfig, *, allow_gga: bool = False) -> PublicCorsConfig:
        if allow_gga is not True:
            raise Error(ErrorCode.INVALID_ARGUMENT, "Explicit allow_gga=True is required")
        if not isinstance(config, CorsConfig):
            raise Error(ErrorCode.INVALID_ARGUMENT, "Expected CorsConfig")
        # Never print or persist credentials. Python strings cannot be reliably erased.
        return PublicCorsConfig(**_native.query(
            self._lib, "configure", self._handle, _text(config.ip),
            _uint(config.port, 1, 65535, "port"), _text(config.mountpoint),
            _text(config.username), _text(config.password), 1))

    def disable_cors(self) -> PublicCorsConfig:
        return PublicCorsConfig(**_native.query(self._lib, "disable", self._handle))

    def get_positioning_status(self) -> PositioningStatus:
        return PositioningStatus(**_native.query(self._lib, "get", self._handle, 5, 0))

    def get_communication_status(self) -> CommunicationStatus:
        """Read the active/requested mode without changing it."""
        return CommunicationStatus(**_native.query(self._lib, "get", self._handle, 6, 0))

    def set_communication_mode(self, mode: CommunicationMode, *, timeout_ms: int = 1000) -> CommunicationStatus:
        """Explicit RAM-only selection; USB reset/disconnect restores single-wire.

        Stop the single-wire master before selecting USB. Does not start CORS,
        reset the receiver, or persist settings. Requires current firmware.
        """
        if isinstance(mode, CommunicationMode):
            mode = int(mode)
        return CommunicationStatus(**_native.query(self._lib, "communication", self._handle,
            _uint(mode, 0, 1, "mode"), _uint(timeout_ms, 1, 60000, "timeout_ms")))

    def start_positioning(self, *, allow_gga: bool = False, timeout_ms: int = 5000) -> PositioningStatus:
        if type(allow_gga) is not bool:
            raise Error(ErrorCode.INVALID_ARGUMENT, "allow_gga must be a bool")
        return PositioningStatus(**_native.query(self._lib, "positioning", self._handle, 1,
            int(allow_gga), _uint(timeout_ms, 1, 60000, "timeout_ms")))

    def stop_positioning(self, *, timeout_ms: int = 5000) -> PositioningStatus:
        return PositioningStatus(**_native.query(self._lib, "positioning", self._handle, 0,
            0, _uint(timeout_ms, 1, 60000, "timeout_ms")))

    def read_events(self, timeout_ms: int = 1000) -> List[Event]:
        return [Event._decode(e) for e in _native.query(
            self._lib, "read", self._handle, _uint(timeout_ms, 1, 60000, "timeout_ms"))]


class Decoder:
    """Offline PUS1 decoder. Accepts one complete 64-byte packet at a time."""
    def __init__(self):
        self._handle = C.c_void_p()
        self._lib = _native.library()
        _native.check(self._lib, self._lib.rtk_module_decoder_open(C.byref(self._handle)))

    def close(self):
        if getattr(self, "_handle", None) and getattr(self, "_lib", None):
            self._lib.rtk_module_decoder_destroy(self._handle)
            self._handle = C.c_void_p()

    def __enter__(self):
        if not self._handle:
            raise Error(ErrorCode.CLOSED, "Decoder is closed")
        return self

    def __exit__(self, *args):
        self.close()

    def __del__(self):
        self.close()

    def reset(self):
        _native.check(self._lib, self._lib.rtk_module_decoder_reset(self._handle))

    def feed(self, packet: bytes) -> List[Event]:
        if not isinstance(packet, (bytes, bytearray, memoryview)) or len(packet) != 64:
            self.reset()
            raise Error(ErrorCode.PROTOCOL, "Expected a 64-byte PUS1 packet")
        data = C.create_string_buffer(bytes(packet))
        return [Event._decode(e) for e in _native.query(self._lib, "decoder_feed", self._handle, data, 64)]
