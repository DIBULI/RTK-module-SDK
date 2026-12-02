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
    // STM32 boot time, not GNSS UTC. Raw uint32 milliseconds wraps after ~49.7 days.
    double uptime_seconds() const noexcept { return uptime_ms / 1000.0; }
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
struct GnssVersion {
    bool valid=false, receiver_fresh=false;
    std::uint32_t received_uptime_ms=0;
    std::optional<std::uint32_t> receiver_age_ms;
    // Receiver-reported identity (e.g. UM980 / UM982), empty when invalid.
    // Never infer a model from missing heading data or an unsupported query.
    std::string model, firmware;
};
// Receiver hardware capability, independent of configuration and solution validity.
struct GnssCapabilities {
    bool identity_valid=false, receiver_fresh=false, dual_antenna_heading=false;
};
struct Heading {
    std::string solution_status, position_type, time_reference, time_status;
    unsigned gps_week=0, tow_ms=0, leap_seconds=0, output_delay_ms=0;
    unsigned tracked_satellites=0, used_satellites=0;
    std::optional<std::int64_t> utc_unix_ms;
    std::optional<double> heading_deg, pitch_deg, baseline_m, heading_sigma_deg, pitch_sigma_deg;
    bool valid=false, fixed=false;
};
// CRC32-checked UNIHEADINGA. Angles are ANT1 -> ANT2, true north clockwise.
// Invalid solutions carry status/time but no usable angles. Check live event age/gaps.
std::optional<Heading> parse_heading(const std::string& sentence);
struct GnssInit {
    unsigned state=0, error=0;
    std::uint32_t commands=0, failures=0, gga_count=0, rmc_count=0;
    std::uint32_t gga_period_ms=0, rmc_period_ms=0, gnss_baud=0, modem_baud=0;
};
enum class PositioningState : unsigned { unknown, starting, running, stopping, stopped, error };
enum class CommunicationMode : unsigned { single_wire=0, usb=1 };
struct CommunicationStatus {
    CommunicationMode active=CommunicationMode::single_wire, target=CommunicationMode::single_wire;
    // pa2_baud is the active DATA/PA2 UART rate, not USB speed. USB mode may
    // report 9600 (application 1.0.4+) or 1000000 (older applications).
    std::uint32_t pa2_baud=0, nominal_rmc_hz=0, switches=0, rmc_queued=0, rmc_dropped=0;
    std::optional<std::uint32_t> usb_sof_age_ms;
};
struct PositioningStatus {
    PositioningState state=PositioningState::unknown;
    unsigned error=0; // 0 OK, 1 timeout, 2 rejected, 3 receiver lost, 4 CORS changed
    bool corrections_allowed=false, gnss_ready=false, requested_enabled=false;
    bool managed=false, cors_configured_enabled=false;
    std::uint32_t generation=0, cors_generation=0, uptime_ms=0;
    double uptime_seconds() const noexcept { return uptime_ms / 1000.0; }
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
// Receiver-native GST estimates (metres, 1 sigma), NOT a confidence score or
// guaranteed accuracy. Match utc AND talker to the associated GGA fix, and
// discard on stream gaps/staleness. Empty fields remain unavailable, not zero.
// Additive API: Position/Event layouts and the USB protocol are unchanged.
struct PositionAccuracy {
    std::string utc, talker;
    std::optional<double> range_rms_m, semi_major_sigma_m, semi_minor_sigma_m;
    std::optional<double> orientation_deg, latitude_sigma_m, longitude_sigma_m, altitude_sigma_m;
};
// Checks NMEA checksum, UTC, field count and numeric ranges. Non-GST/malformed
// input returns nullopt. Accepts a sentence with or without a final CR/LF.
std::optional<PositionAccuracy> parse_position_accuracy(const std::string& sentence);
// Independent GNSS/RTK chip carrier-phase RTK output (ADRNAVA), not the GGA-selected
// navigation result. Additive API: existing Position/Event layouts unchanged.
struct RtkNavigation {
    Position position;
    std::string solution_status, position_type, time_reference, time_status;
    unsigned gps_week=0, tow_ms=0, leap_seconds=0, output_delay_ms=0, tracked_satellites=0;
    std::optional<std::int64_t> utc_unix_ms;
    std::optional<double> latitude_sigma_m, longitude_sigma_m, altitude_sigma_m, solution_age_s;
    bool valid=false;
};
// Validates Unicore CRC32, mandatory fields/ranges and receiver solution status.
// Invalid solutions remain identifiable but have no usable Position coordinates.
// UTC conversion uses the report's GPS time and leap seconds, never a fixed 18.
std::optional<RtkNavigation> parse_rtk_navigation(const std::string& sentence);
// Types: gnss_raw, rtcm_raw, nmea, position, status, cors_config,
// usb_stats, gnss_init, version, gap, rtk_position, heading. raw is a fragment, NOT a complete RTCM frame.
// rtk_position has position + original ADRNAVA in sentence; use parse_rtk_navigation
// for native covariance/time/status. Original GGA position events remain unchanged.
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
    // Control snapshot works in either communication mode on current firmware.
    // Older firmware falls back to a bulk snapshot (up to 2.5 s).
    GnssInit get_gnss_init();
    // Cached CRC-validated receiver VERSION, NOT STM32's application version.
    // Firmware 0.2.5+; older firmware throws unsupported. No UART/config writes.
    GnssVersion get_gnss_version();
    GnssCapabilities get_gnss_capabilities();
    // Configuration is RAM only. allow_gga must explicitly be true.
    // Returned public readback means accepted, NOT authenticated/FIX.
    PublicCorsConfig configure_cors(const CorsConfig&, bool allow_gga=false);
    PublicCorsConfig disable_cors();
    // Real GNSS/RTK chip RTK-engine control through STM32. Requires the PRK1 capability.
    // Stop preserves GNSS/PPS/time and RAM CORS credentials, blocks corrections.
    // Start restores RTK; allow_gga=true is required to resume configured CORS.
    // Success requires the receiver's checksummed command ACK, not a USB ACK.
    // Consumed stream events are retained; old queued positions are not hidden.
    PositioningStatus get_positioning_status();
    PositioningStatus start_positioning(bool allow_gga=false, unsigned timeout_ms=5000);
    PositioningStatus stop_positioning(unsigned timeout_ms=5000);
    // Opening USB never selects a mode. Current firmware boots in single-wire.
    // PA2 single-wire transport/protocol is NOT a public SDK interface.
    CommunicationStatus get_communication_status();
    // Explicit RAM-only selection, capability-checked and read back before success.
    // USB reset/disconnect/suspend >=300 ms restores single-wire; close() does not.
    // Switching to USB interrupts the PA2 single-wire session. Stop its master first.
    // Does not start/stop positioning, reconfigure CORS, or update firmware.
    CommunicationStatus set_communication_mode(CommunicationMode, unsigned timeout_ms=1000);
    // Empty vector on a no-data timeout or an incomplete metadata fragment.
    // Bulk events require USB mode; single-wire returns busy, without switching it.
    // timeout_ms must be 1..60000. Errors/disconnects are exceptions, not timeouts.
    std::vector<Event> read_events(unsigned timeout_ms=1000);
private:
    struct Impl;
    std::unique_ptr<Impl> impl_;
};
std::string to_json(const Version&);
std::string to_json(const Heading&);
std::string to_json(const GnssCapabilities&);
std::string to_json(const GnssVersion&);
std::string to_json(const Status&);
std::string to_json(const PublicCorsConfig&);
std::string to_json(const GnssInit&);
std::string to_json(const PositioningStatus&);
std::string to_json(const CommunicationStatus&);
std::string to_json(const UsbStats&);
std::string to_json(const Position&);
std::string to_json(const PositionAccuracy&);
std::string to_json(const RtkNavigation&);
std::string to_json(const Event&);
std::string to_json(const std::vector<Event>&);
std::string to_json(const std::vector<DeviceInfo>&);
} // namespace rtk_module
