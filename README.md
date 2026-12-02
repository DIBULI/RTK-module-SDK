# RTK-module-SDK

Binary distribution of SDK **0.2.8**: matching C++17 headers, shared libraries,
Python 3.9+ bindings, examples and documentation. No C++ implementation sources
or static libraries are included. Use the complete matching snapshot identified
by `SHA256SUMS`.

## Functionality

- Device enumeration, actual UM980 / UM982 receiver identity, versions and diagnostics.
- GNSS positions, independent RTK results, receiver accuracy estimates, raw
  GNSS/RTCM streams and device/4G/SIM/CORS status.
- CORS configuration with explicit GGA permission and positioning start/stop.
- Recorded USB stream decoding and supported application firmware update.
- UM982 dual-antenna heading, pitch, baseline and solution validity. Unknown
  receiver identities are never inferred from absent heading output.
- Preserves macOS bus-zero selection and burst USB reception fixes.
- Communication-mode queries and switching accept the 9600 baud DATA/PA2
  output of application 1.0.4, while retaining older 1 Mbps firmware support.
  This UART rate is separate from USB connection speed.

Only USB is supported. Single-wire protocol is not publicly provided.
Query capabilities; unsupported commands never pretend to succeed. Missing
positions are not a fresh FIX and raw fragments must not be joined across gaps.

| Runtime | Platform baseline |
| --- | --- |
| linux-x64 | Ubuntu 20.04 / GLIBC 2.31; compatible with 22.04/24.04 |
| linux-arm64 | 64-bit AArch64, Ubuntu 20.04 / GLIBC 2.31; compatible with 22.04/24.04 |
| windows-x64 | Windows 10+, MSVC 2022; WinUSB and VC++ runtime required |
| macos-arm64 | Apple Silicon, macOS 13+ |
| macos-x86_64 | Intel, macOS 13+ SDK library |

Windows .lib files are DLL import libraries. Matching libusb and licenses are
included. See [build information](BUILDINFO.md).

Linux ARM64 package: [RTK-module-SDK-0.2.8-linux-arm64.zip](https://github.com/DIBULI/RTK-module-SDK/releases/download/v0.2.8/RTK-module-SDK-0.2.8-linux-arm64.zip).
It contains matching headers, C++/Python bindings, documentation, the SDK shared
library and libusb. Use a 64-bit Linux userland; 32-bit ARM and musl are not supplied.

## Linux USB permissions

Run once from this directory as administrator:

```sh
sudo install -m 0644 packaging/70-rtk-module.rules /etc/udev/rules.d/
sudo groupadd -f plugdev
sudo usermod -aG plugdev "$(id -un)"
sudo udevadm control --reload-rules
```

Log out/in after group changes, then reconnect USB. Desktop users can also
receive uaccess permission. Run daily applications as a normal user, not root.
ACCESS indicates permissions; BUSY usually means another process owns the
interface. Only one client may read a device at a time.

## Documentation

[C++](docs/cpp.md), [Python](docs/python.md), [API](docs/api.md),
[accuracy estimates](docs/position-accuracy.md), [dual-antenna heading](docs/heading.md),
[communication modes](docs/communication-modes.md),
[firmware upgrade](docs/firmware-update.md).

CORS configuration is temporary device RAM state. Closing a Client does not stop
CORS. Passwords are not returned by public configuration queries. Never commit
credentials or device recordings.
