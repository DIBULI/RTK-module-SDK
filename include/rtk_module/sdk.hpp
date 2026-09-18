#pragma once
#include <cstdint>
#include <memory>
#include <optional>
#include <stdexcept>
#include <string>
#include <vector>
#include <functional>

namespace rtk_module {
using Bytes = std::vector<std::uint8_t>;
enum class ErrorCode { invalid_argument=1, no_device, busy, usb, protocol, unsupported, closed, uncertain };
class Error : public std::runtime_error {
public:
    ErrorCode code;
    Error(ErrorCode code, const std::string& message) : std::runtime_error(message), code(code) {}
};
enum class Component : std::uint16_t { bootloader=1, application=2 };
struct DeviceInfo { std::string serial; unsigned bus=0, address=0; };
struct DfuDevice { std::string serial; unsigned bus=0, address=0; };
struct FirmwareInfo { std::uint32_t payload_size=0, crc32=0; };
struct UpdateResult {
    int code=0, cause=0, transport_result=0;
    unsigned dfu_status=255, dfu_state=255;
    std::size_t bytes_acked=0;
    bool write_attempted=false, commit_attempted=false;
    std::string message;
};
// Read-only enumeration/validation. DFU and bridge runtime share a VID/PID;
// identity checks include product, manufacturer and exact DFU descriptors.
std::vector<DfuDevice> list_dfu_devices();
FirmwareInfo validate_firmware(const Bytes& packet);
// Exact, freshly enumerated bus/address/serial required. Updates application
// only; no automatic reset, re-enumeration, retry, bootloader or factory write.
// Close Client first. Callbacks execute on caller's thread, must not throw.
// Acknowledged 100% is NOT success; code==0 means final commit was verified.
// On success press RESET manually. On indeterminate commit inspect before retry.
UpdateResult update_firmware(const DfuDevice&, const Bytes&,
    const std::function<void(std::size_t,std::size_t)>& progress={},
    const std::function<bool()>& cancel={});
struct Version { unsigned component=0, major=0, minor=0, patch=0; bool diagnostic=false; };
struct Status {
    bool gnss_detected=false, nmea_fresh=false, modem_detected=false, pdp_active=false;
    bool tcp_connected=false, ntrip_accepted=false, configured=false, cors_enabled=false;
    unsigned sim=0, pin=0, registration=0, fix_quality=0, satellites=0;
    unsigned error=0, rtcm_format=0, phase=0, command=0, port=0, led_pattern=0;
    std::string ip;
    std::uint32_t uptime_ms=0, generation=0;
    std::optional<std::uint32_t> gnss_age_ms, nmea_age_ms, rtcm_age_ms;
    std::uint32_t gnss_bytes=0, nmea_frames=0, nmea_bad=0, network_bytes=0;
    std::uint32_t rtcm_frames=0, rtcm_crc_errors=0, gnss_queued_bytes=0, gnss_tx_drops=0;
    std::uint32_t gnss_upstream_drops=0, uart_errors=0, reconnects=0, config_applied=0, gnss_sent_bytes=0;
};
struct PublicCorsConfig {
    bool enabled=false, credentials_present=false;
    std::uint32_t generation=0;
    std::string ip, mountpoint, username;
    unsigned port=0;
};
struct CorsConfig {
    std::string ip;
    unsigned port=0;
    std::string mountpoint, username, password;
};
struct GnssInit {
    unsigned state=0, error=0;
    std::uint32_t commands=0, failures=0, gga_count=0, rmc_count=0;
    std::uint32_t gga_period_ms=0, rmc_period_ms=0, gnss_baud=0, modem_baud=0;
};
struct UsbStats {
    std::uint32_t session=0, gnss_dropped_bytes=0, rtcm_dropped_bytes=0;
    std::uint32_t gnss_uart_gaps=0, gnss_queued=0, rtcm_queued=0;
};
struct Position {
    std::string utc, solution;
    unsigned quality=0, satellites=0;
    std::optional<double> latitude_deg, longitude_deg, altitude_msl_m, geoid_separation_m;
    std::optional<double> ellipsoid_height_m, hdop, differential_age_s;
    std::string station_id;
};
// Types: gnss_raw, rtcm_raw, nmea, position, status, cors_config,
// usb_stats, gnss_init, version, gap. raw is a fragment, NOT a complete RTCM frame.
struct Event {
    std::string type;
    std::uint32_t uptime_ms=0;
    unsigned channel=0;
    Bytes raw;
    std::string sentence, reason;
    bool checksum_valid=false;
    std::optional<std::uint32_t> expected_sequence, received_sequence;
    std::optional<Position> position;
    std::optional<Status> status;
    std::optional<PublicCorsConfig> cors_config;
    std::optional<UsbStats> usb_stats;
    std::optional<GnssInit> gnss_init;
    std::optional<Version> version;
};

// Offline decoder. One exact 64-byte PUS1 packet per feed(). No USB or writes.
class Decoder {
public:
    Decoder();
    ~Decoder();
    Decoder(const Decoder&)=delete;
    Decoder& operator=(const Decoder&)=delete;
    void reset();
    std::vector<Event> feed(const Bytes& packet);
private:
    struct Impl;
    std::unique_ptr<Impl> impl_;
};

// Single-owner synchronous client. Not thread-safe; never share a device with
// the CLI, another Client or another process. No auto reset/detach/reconnect.
class Client {
public:
    static std::vector<DeviceInfo> list_devices();
    explicit Client(const std::string& serial, unsigned bus=0, unsigned address=0);
    ~Client();
    Client(const Client&)=delete;
    Client& operator=(const Client&)=delete;
    void close() noexcept;
    Version get_version(Component component=Component::application);
    Status get_status();
    PublicCorsConfig get_cors_config();
    // Wait up to 2.5 s for the next bulk PGI1 snapshot (not a control query).
    // Consumed events are retained for read_events; drain before repeated calls.
    GnssInit get_gnss_init();
    // Configuration is RAM only. allow_gga must explicitly be true.
    // Returned public readback means accepted, NOT authenticated/FIX.
    PublicCorsConfig configure_cors(const CorsConfig&, bool allow_gga=false);
    PublicCorsConfig disable_cors();
    // Empty vector on a no-data timeout or an incomplete metadata fragment.
    // timeout_ms must be 1..60000. Errors/disconnects are exceptions, not timeouts.
    std::vector<Event> read_events(unsigned timeout_ms=1000);
private:
    struct Impl;
    std::unique_ptr<Impl> impl_;
};
std::string to_json(const Version&);
std::string to_json(const Status&);
std::string to_json(const PublicCorsConfig&);
std::string to_json(const GnssInit&);
std::string to_json(const UsbStats&);
std::string to_json(const Position&);
std::string to_json(const Event&);
std::string to_json(const std::vector<Event>&);
std::string to_json(const std::vector<DeviceInfo>&);
} // namespace rtk_module
