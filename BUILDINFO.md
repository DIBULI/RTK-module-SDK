# Binary provenance

SDK version: 0.2.5. All four platform artifacts come from successful GitHub
Actions build 37042006704. Source identity is in `SOURCE_COMMIT`; file identities
are in `SHA256SUMS`.

- Linux x64: Ubuntu 20.04 container, GCC 9, GLIBC 2.31 distribution baseline.
- Windows x64: MSVC 2022 and matching libusb 1.0.27.
- macOS arm64/x86_64: deployment target 13.0 and matching libusb 1.0.27.
- USB reader, protocol, positioning and firmware guard tests passed in CI.
  Host tests are not proof of physical operation on every OS/device combination.

No credentials, recordings or firmware payloads are included. ABI remains 1;
use complete matching headers and runtime.
