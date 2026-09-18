# Binary provenance

SDK version: 0.1.0. Source commit is recorded verbatim in `SOURCE_COMMIT`.

- Windows x64 and macOS arm64/x86_64: GitHub Actions `SDK binaries`, source repository run [35323873728](https://github.com/DIBULI/RTK-module/actions/runs/35323873728), successful per-platform jobs. Python/C++ protocol and update guard tests passed.
- Linux x64: same SDK sources, built on the build server in a **network-disabled Ubuntu 20.04.6 container**, GCC 9.4, libusb 1.0.23. C++/Python, firmware interop and update guard tests passed. SDK maximum GLIBC import: **2.14**; distributed compatibility baseline remains Ubuntu 20.04 / GLIBC 2.31 because other runtime libraries may require it. The GitHub Linux job uses the same Ubuntu20.04 baseline.
- macOS deployment target: 13.0 (both SDK and libusb). Ad-hoc signed, not notarized.
- libusb official Windows/macOS release 1.0.27; archive SHA256:
  - `.7z`: `19835e290f46fab6bd8ce4be6ab7dc5209f1c04bad177065df485e51dc4118c8`
  - `.tar.bz2`: `ffaa41d741a8a3bee244ac8e54a72ea05bf2879663c098c82fc5757853441575`

No receiver/CORS credentials or device recordings are included. This is not a firmware upgrade bundle.
