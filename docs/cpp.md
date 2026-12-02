# C++ SDK

先按[总览](../README.md)安装。公开接口位于 `include/rtk_module/sdk.hpp`，
命名空间 `rtk_module`，要求C++17。使用同版本头文件和动态库。

## 集成CMake

独立应用使用安装后的包：

```cmake
cmake_minimum_required(VERSION 3.16)
project(my_rtk_app LANGUAGES CXX)
include(/absolute/path/to/RTK-module-SDK/cmake/RTKModuleSDK.cmake)
add_executable(my_rtk_app main.cpp)
target_link_libraries(my_rtk_app PRIVATE RTKModule::SDK)
```

将 SDK 路径换成实际目录。本发行包使用已编译动态库，不需要构建实现源码。
Linux 下会根据目标架构自动选择 `runtime/linux-x64` 或
`runtime/linux-arm64`（`aarch64` / `arm64`）。交叉编译时由 CMake 工具链
设置目标架构；动态库、应用和目标系统均须为同一架构。

## 枚举、查询和读取

```cpp
#include <rtk_module/sdk.hpp>
#include <iostream>

int main() {
    try {
        auto devices = rtk_module::Client::list_devices();
        if (devices.size() != 1) return 2; // 多设备由用户明确选择
        auto d = devices.front();
        rtk_module::Client client(d.serial, d.bus, d.address);
        std::cout << rtk_module::to_json(client.get_version()) << '\n';
        std::cout << rtk_module::to_json(client.get_status()) << '\n';
        for (unsigned i = 0; i < 200; ++i) {
            for (const auto& e : client.read_events(100)) {
                if (e.position) {
                    const auto& p = *e.position;
                    std::cout << p.solution << " satellites=" << p.satellites;
                    if (p.latitude_deg && p.longitude_deg)
                        std::cout << " lat=" << *p.latitude_deg << " lon=" << *p.longitude_deg;
                    std::cout << '\n';
                } else if (e.type == "gap") {
                    // 清除应用层未完成的报文，不跨缺口拼接。
                }
            }
        }
    } catch (const rtk_module::Error& e) {
        std::cerr << int(e.code) << ": " << e.what() << '\n';
        return 1;
    }
} // RAII释放USB；不是关闭STM32上的CORS
```

现成可执行示例：`your-build/rtk-module-monitor SERIAL 20`。会向终端打印定位，
不写数据集、不上传、不配置设备。空参只枚举。

## CORS配置

```cpp
rtk_module::CorsConfig config;
config.ip = "192.0.2.1"; // 示例地址，替换成用户指定Caster
config.port = 8002;
config.mountpoint = "AUTO";
config.username = "YOUR_ACCOUNT";
config.password = password_from_secure_input; // 不放在源码或命令行
auto accepted = client.configure_cors(config, true); // 明确允许发送设备GGA
// accepted仅表示配置读回一致；随后查NTRIP、RTCM age和定位质量。
// client.disable_cors(); // 显式停用并清空；按需调用，不要自动调用
```

`ErrorCode::uncertain` 代表可能已生效，不要自动重复设置。密码缓冲由调用者管理，
SDK只擦除自己构造的控制传输副本，不会修改调用者的 `config.password`。

## 启停RTK与运行时间

启停GNSS/RTK 芯片 RTK使用 `client.stop_positioning()` / `client.start_positioning(true)`，
查看 `client.get_positioning_status()`。这是真正的接收机控制，保留授时，
不是隐藏SDK位置；执行超时后先回读状态，不盲目重发。
设备运行秒数用 `client.get_status().uptime_seconds()`。

## 离线解码

`Decoder decoder; decoder.feed(packet);` 接收恰好64字节 `Bytes`，返回 `std::vector<Event>`。
兼容现有 `prism-stm32-stream --record` 的 `.pus` 文件，按64字节顺序读取。
末尾不足64字节应报错，不应静默丢弃。新文件使用新Decoder或先 `reset()`。
协议错误会清除内部半包状态并抛出异常；建议停止并检查文件/链路。

完整字段、错误码和Python对照见 [API](api.md)。
