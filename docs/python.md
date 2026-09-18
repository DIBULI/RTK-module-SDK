# Python 集成

Python 3.9+，C++ 原生库通过 ctypes 加载，不要求开发者编译 C++。

```bash
python3 -m pip install /path/to/RTK-module-SDK/python
export RTK_MODULE_LIBRARY=/path/to/RTK-module-SDK/runtime/linux-x64/librtk_module.so.1
python3 /path/to/RTK-module-SDK/examples/python/monitor.py --help
```

macOS 选择对应架构的 `librtk_module.1.dylib`；Windows 指向 `rtk_module.dll`，保持配套 libusb DLL 在同目录。

```python
from rtk_module import Client

devices = Client.list_devices()
if len(devices) != 1:
    raise RuntimeError('请选择准确设备')
d = devices[0]
with Client(d.serial, d.bus, d.address) as client:
    print(client.get_version())
    print(client.get_status())
    for event in client.read_events(1000):
        if event.position:
            print(event.position)
```

运行时查询、配置和离线 Decoder 的语义与 C++ 一致，字段见 [api.md](api.md)。
当前 Python 层未导出 USB 固件升级 API；该功能通过 C++ SDK 或 RTK-module Viewer 使用。
`configure_cors.py` 涉及实时位置发送与设备 RAM 配置，运行前核对账号、caster 及位置授权；不要把密码写进数据集或日志。
