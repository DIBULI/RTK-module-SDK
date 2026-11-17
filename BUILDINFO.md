# Binary provenance

SDK version: 0.2.7. All four platform artifacts come from successful GitHub
Actions build 44040107878. Source identity is in `SOURCE_COMMIT`; file identities
are in `SHA256SUMS`.

- Linux x64: Ubuntu 20.04 container, GCC 9, GLIBC 2.31 distribution baseline.
- Windows x64: MSVC 2022 and matching libusb 1.0.27.
- macOS arm64/x86_64: deployment target 13.0 and matching libusb 1.0.27.
- All 10 SDK test suites passed on each platform, including C++/Python heading,
  actual receiver identity, USB reading and firmware update guards.
- Local read-only USB confirmed UM982 identity; current single-wire mode was
  preserved. This release does not claim fresh hardware testing on every OS.

No credentials, recordings or firmware payloads are included. ABI remains 1;
use complete matching headers and runtime.
