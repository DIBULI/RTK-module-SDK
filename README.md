# RTK-module-SDK

RTK-module 主机 SDK **二进制发行仓库**。只发布 C++ 头文件、编译好的动态库、Python 封装、示例和接口文档；不放 C++/C 实现源码，也不提供静态库。

实现源码、测试、GitHub Actions 构建位于 [RTK-module/sdk](https://github.com/DIBULI/RTK-module/tree/master/sdk)。
发行版本 0.1.0；应用固件要求 bridge runtime 0.2.0+（测试使用 0.2.1），不接受 diagnostic 固件作为运行时数据接口。
USB 固件升级要求已安装 RTK-module 专用 DFU Bootloader。

| 目录 | ABI / 系统 |
|---|---|
| `runtime/linux-x64` | GCC 9、C++17、Ubuntu 20.04 GLIBC 2.31 基线，兼容 22.04/24.04 |
| `runtime/windows-x64` | MSVC 2022 Release、Windows 10+；需要 WinUSB 及 VC++ 运行库 |
| `runtime/macos-arm64` | Apple Silicon、macOS 13+ |
| `runtime/macos-x86_64` | Intel、macOS 13+ |

`.lib` 是 Windows DLL 的导入库，不是 SDK 静态实现。libusb 的匹配动态库与许可随包提供。
`SOURCE_COMMIT` 是源仓库构建提交，`SHA256SUMS` 用于核对完整头文件/动态库快照。

## C++

```cmake
include(/path/to/RTK-module-SDK/cmake/RTKModuleSDK.cmake)
add_executable(example main.cpp)
target_compile_features(example PRIVATE cxx_std_17)
target_link_libraries(example PRIVATE RTKModule::SDK)
```

把对应 `runtime` 内的动态库和你的应用一起打包；不要混用其他提交的头文件。
Windows 要将两个 DLL 放到 exe 同目录；Linux 用 `$ORIGIN` RUNPATH 或 `LD_LIBRARY_PATH`；macOS 将 dylib 放 Frameworks 并设置 `@rpath`。

```cpp
#include <rtk_module/sdk.hpp>
int main() {
    const auto devices = rtk_module::Client::list_devices();
    if (devices.empty()) return 1;
    const auto& d = devices.front();
    rtk_module::Client client(d.serial, d.bus, d.address);
    for (const auto& event : client.read_events(1000)) {
        // position / nmea / status / usb_stats / gnss_init / gap ...
    }
}
```

## Python

```bash
python3 -m pip install ./python
export RTK_MODULE_LIBRARY="$PWD/runtime/linux-x64/librtk_module.so.1"
python3 examples/python/monitor.py --help
```

macOS 将路径改为 `runtime/macos-arm64/librtk_module.1.dylib` 或 x86_64 对应文件。
Windows PowerShell 使用 `$env:RTK_MODULE_LIBRARY = 'C:\path\runtime\windows-x64\rtk_module.dll'`。
Python 3.9+，原生 DLL 与 Python 进程架构必须匹配。

## 接口及升级

- [字段与运行时 API](docs/api.md)
- [USB 固件更新 API](docs/firmware-update.md)（当前为 C++；Python 封装仍是运行时/离线数据 API）
- [C++ 使用说明](docs/cpp.md)、[Python 使用说明](docs/python.md)

单个 Client 单线程独占 USB。只读查询不更改设备配置；配置 CORS 需要显式允许发送实时 GGA，账号密码不被日志或配置回读输出。CORS 配置在 STM32 RAM 中，不是持久化存储。

SDK 不提供或内嵌 RTK 解算算法，位置结果来自接收机。GSV/GSA/RMC 通过完整 NMEA 事件返回；GGA 另有结构化 `Position`。
