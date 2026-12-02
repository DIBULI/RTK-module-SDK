# Binary provenance

SDK version: 0.2.8. All five runtimes use the same implementation commit recorded
in `SOURCE_COMMIT`; file hashes are in `SHA256SUMS`. ABI remains 1.

- Windows x64, Linux x64 and both macOS architectures:
  https://github.com/DIBULI/RTK-module/actions/runs/46901394235
- Linux ARM64:
  https://github.com/DIBULI/RTK-module/actions/runs/46901420970
- Linux x64/ARM64: Ubuntu 20.04 containers, GCC 9, GLIBC 2.31 baseline;
  matching bundled libusb and `$ORIGIN` runtime path.
- Windows x64: MSVC 2022, matching libusb 1.0.27.
- macOS arm64/x86_64: deployment target 13.0, matching libusb 1.0.27.
- All 10 SDK test suites passed on each platform. Communication tests include
  current 9600 baud and legacy 1 Mbps firmware, pending mode transitions,
  malformed/unknown rates and no repeated writes after uncertain outcomes.
- Packaged ARM64 C++ and Python validation passed. Binary architecture,
  matching headers and source identity were checked before assembly.

This release is validated offline; no hardware update, device configuration or
Viewer release was performed. No credentials, recordings, private C++
implementation sources or firmware payloads are included.
