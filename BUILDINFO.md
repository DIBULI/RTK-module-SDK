# Binary provenance

SDK version: 0.2.7. The original four runtimes come from GitHub Actions build
44040107878. Linux ARM64 was built from the same implementation commit by
build 46857256695. Source identity is in `SOURCE_COMMIT`; file identities are
in `SHA256SUMS`. The public SDK version and ABI are unchanged.

- Linux x64: Ubuntu 20.04 container, GCC 9, GLIBC 2.31 distribution baseline.
- Linux ARM64: native AArch64 runner, Ubuntu 20.04 container, GCC 9 and
  GLIBC 2.31 distribution baseline; bundled libusb and `$ORIGIN` runtime path.
- Windows x64: MSVC 2022 and matching libusb 1.0.27.
- macOS arm64/x86_64: deployment target 13.0 and matching libusb 1.0.27.
- All 10 SDK test suites passed on each platform, including C++/Python heading,
  actual receiver identity, USB reading and firmware update guards.
- ARM64 packaged-library C++ and Python tests passed. The public distribution
  workflow additionally checks CMake runtime selection and Python loading on
  native ARM64 Ubuntu 20.04, 22.04 and 24.04.
- Local read-only USB confirmed UM982 identity; current single-wire mode was
  preserved. This release does not claim fresh hardware testing on every OS.
  The ARM64 addition was tested offline, without a connected RTK Module.

No credentials, recordings or firmware payloads are included. ABI remains 1;
use complete matching headers and runtime.
