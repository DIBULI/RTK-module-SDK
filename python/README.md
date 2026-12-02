# RTK-module Python SDK

Python 3.9+。依赖同版本 C++ SDK 的 `librtk_module` 动态库和系统 libusb；
不是 CLI 的 subprocess 包装，也不需要 PyUSB。
SDK 0.2.8 支持应用 1.0.4 的 USB 模式 PA2 9600 baud 状态，并兼容旧 1 Mbps 固件。
升级时同时替换本包的 Python 文件和原生动态库；只更新 Python 文件不能修复旧库的校验限制。

使用发行包内对应平台的动态库，再安装本目录：

```sh
python3 -m pip install .
export RTK_MODULE_LIBRARY=/absolute/path/to/RTK-module-SDK/runtime/linux-x64/librtk_module.so.1
```

macOS 使用 `.dylib`；两端必须使用同架构的原生库。
Linux ARM64 将上述库路径改为 `runtime/linux-arm64/librtk_module.so.1`，
使用 64 位 ARM Python，并保留库旁边配套的 `libusb-1.0.so.0`。
完整接口、权限、示例和测试边界见 [Python 指南](../docs/python.md)。
