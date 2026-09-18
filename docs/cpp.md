# C++ 集成

本仓库只有预编译动态库，**不要 add_subdirectory SDK 源码**。

```cmake
cmake_minimum_required(VERSION 3.16)
project(monitor LANGUAGES CXX)
include(/absolute/path/RTK-module-SDK/cmake/RTKModuleSDK.cmake)
add_executable(monitor /absolute/path/RTK-module-SDK/examples/cpp/monitor.cpp)
target_compile_features(monitor PRIVATE cxx_std_17)
target_link_libraries(monitor PRIVATE RTKModule::SDK)
```

编译并运行 `monitor` 会枚举设备；`monitor SERIAL 20` 只读 20 秒并输出 JSON（包含定位）。
多个开发板若使用相同全零序号，应用中使用 `Client(serial, bus, address)` 明确选择，不自动猜测目标。

运行时部署：Linux 复制 `librtk_module.so.1`、`libusb-1.0.so.0` 并配置 RUNPATH，系统还需 libudev。
macOS 复制两个 dylib 到 app Frameworks，设置可解析的 `@rpath`；最低部署目标 13.0。
Windows 用 MSVC2022 Release x64（/MD），复制两个 DLL 到 exe 同目录并安装 VC++ Runtime；`.lib` 仅供链接 DLL。
不要混用 Debug/Release STL ABI，不混用 MinGW/MSVC C++ ABI。

`read_events()` 返回 USB 解码后的事件；`position` 源自 GGA，GSV/GSA/RMC 使用 `nmea` 事件解析。
不要在 GUI 线程同步读 USB，同一个 Client 只由一个工作线程使用。
需要持续状态时读 `status`/`gnss_init` 流事件，避免反复调用会等待下一包的 `get_gnss_init()`。

CORS 操作需要显式 `configure_cors(config, true)` 允许 GGA 位置发送；`close()` 不停用 CORS，`disable_cors()` 才会改变板上的配置。
配置仅 RAM 保存。详细字段见 [api.md](api.md)，升级见 [firmware-update.md](firmware-update.md)。
