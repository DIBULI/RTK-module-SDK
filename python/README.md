# RTK-module Python SDK

Python 3.9+。依赖同版本 C++ SDK 的 `librtk_module` 动态库和系统 libusb；
不是 CLI 的 subprocess 包装，也不需要 PyUSB。

先按仓库 [SDK 文档](../README.md) 选择预编译原生库，再安装本目录：

```sh
python3 -m pip install .
export RTK_MODULE_LIBRARY=/absolute/path/to/RTK-module-SDK/runtime/linux-x64/librtk_module.so.1
```

macOS 使用 `.dylib`；两端必须使用同架构的原生库。
完整接口、权限、示例和测试边界见 [Python 指南](../docs/python.md)。
