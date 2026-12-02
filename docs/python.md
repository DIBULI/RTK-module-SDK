# Python SDK

Python3.9+；使用本包同架构动态库并设置 `RTK_MODULE_LIBRARY`，再安装 `python`。
标准库ctypes调用同一套C++实现，无PyUSB、无CLI子进程、无Python RTK算法。
在仓库根目录运行 `python3 -m pip install ./python`，并设置 `RTK_MODULE_LIBRARY`
为 `runtime/linux-x64/librtk_module.so.1` 的绝对路径；macOS/Windows 换成对应的
dylib/DLL。平台和 USB 权限见[总览](../README.md)。

Linux ARM64（AArch64）在发行包根目录设置：

```sh
export RTK_MODULE_LIBRARY="$PWD/runtime/linux-arm64/librtk_module.so.1"
python3 -m pip install ./python
```

请保留同目录的 `libusb-1.0.so.0`，并使用 64 位 ARM Python。

## 读取实时GNSS/RTK和4G状态

```python
import time
from rtk_module import Client, Component

devices = Client.list_devices()
if len(devices) != 1:
    raise RuntimeError("请明确选择设备")
device = devices[0]
with Client(device.serial, bus=device.bus, address=device.address) as client:
    print(client.get_version(Component.APPLICATION))
    print(client.get_version(Component.BOOTLOADER))
    print(client.get_status())       # GNSS、SIM、入网、TCP/NTRIP、RTCM、错误计数
    print(client.get_gnss_init())    # 初始化状态、GGA/RMC频率、串口波特率
    deadline = time.monotonic() + 20
    while time.monotonic() < deadline:
        for event in client.read_events(timeout_ms=250):
            if event.position is not None:
                p = event.position
                print(p.solution, p.satellites, p.latitude_deg, p.longitude_deg,
                      p.altitude_msl_m, p.ellipsoid_height_m)
            elif event.type == "nmea":
                # 包括RMC/GSA/GSV等；用checksum_valid判断校验，SDK不伪造未输出字段。
                pass
            elif event.type == "gap":
                # 清除应用层半包/未完成报文。
                print("数据缺口:", event.reason, event.channel)
```

所有返回对象都是dataclass；未提供的值为 `None`，不是0。`read_events()`无数据超时返回
`[]`；断线、协议错误抛出 `Error`，`e.code` 为 `ErrorCode`。
Client/Decoder都支持 `with`、幂等 `close()`；关闭后操作抛 `CLOSED`。

## 临时配置CORS

```python
from getpass import getpass
from rtk_module import Client, CorsConfig

config = CorsConfig(ip="192.0.2.1", port=8002, mountpoint="AUTO",
                    username="YOUR_ACCOUNT", password=getpass("CORS password: "))
with Client("YOUR_24_HEX_UID") as client:
    accepted = client.configure_cors(config, allow_gga=True)
    print(accepted)  # 公开配置，不包含密码
```

上面示例地址需要替换。`allow_gga=True`须经用户许可；不允许用字符串 `"false"` 等含糊值。
`get_cors_config()`只返回公共信息。`disable_cors()`清空运行配置；真实MCU重启也会清空。
不要对CORS密码使用 `asdict(config)`、日志或命令行参数；SDK并不能阻止应用自行泄漏。

直接可运行的示例（仓库根目录）：

```sh
python examples/python/monitor.py SERIAL --seconds 20
python examples/python/configure_cors.py SERIAL \
  --ip 192.0.2.1 --port 8002 --mountpoint AUTO --username YOUR_ACCOUNT --allow-gga
python examples/python/configure_cors.py SERIAL --disable
python examples/python/replay.py /path/to/capture.pus
```

## 启停RTK与运行时间

启停GNSS/RTK 芯片 RTK使用 `client.stop_positioning()` / `client.start_positioning(allow_gga=True)`，
查看 `client.get_positioning_status()`。保留授时，不是只隐藏SDK位置，
启停执行超时后先回读状态，不盲目重发。设备运行秒数用 `client.get_status().uptime_seconds`。

## 读取原始数据

`event.type == "gnss_raw"` 或 `"rtcm_raw"` 时，`event.raw` 为原始 `bytes` 片段。
可由应用写到自己的录制文件，但必须同时记录 `gap` 事件，不能假设连续或每个事件都是完整帧。
GNSS原始数据包含接收机实际输出的全部字节；未配置输出的原始卫星观测不会凭空出现。
`.pus`文件离线解析使用 `Decoder.feed(packet)`，不需要USB设备，但仍需要原生库。

与C++的命名、字段和错误语义对应关系见 [API](api.md)。
