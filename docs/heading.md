# 双天线定向与接收机型号

SDK 0.2.7 的 `get_gnss_version().model` 返回接收机实际身份，例如 UM980、UM982。
查询失败、旧固件不支持或身份尚未取得时，不应按“没有定向”猜测为 UM980。
`valid` 表示身份缓存有效，`receiver_fresh` 表示接收机最近仍有有效回复。

`get_gnss_capabilities().dual_antenna_heading` 表示已识别硬件具备定向能力；
不能证明天线接好或定向解有效。UM982 需要模块应用 1.0.2+ 输出定向报文；
1.0.3 支持 UM980/UM982 启动波特率自动配置。型号查询本身不更改接收机配置。

```python
from rtk_module import Client, parse_heading
with Client(serial) as client:
    receiver = client.get_gnss_version()
    print(receiver.model if receiver.valid else "Unknown")
    while True:
        for event in client.read_events():
            if event.type == "gap":
                # 清除缓存的定向结果。
                pass
            elif event.type == "heading":
                heading = parse_heading(event.sentence)
                if heading and heading.valid:
                    print(heading.heading_deg, heading.pitch_deg,
                          heading.baseline_m, heading.fixed)
```

C++ 使用同名 `get_gnss_version()`、`get_gnss_capabilities()` 和 `parse_heading()`。
解析器校验 UNIHEADINGA CRC。返回解状态、固定/浮点状态、GPS 周/毫秒、UTC、
输出延迟、卫星数、航向/俯仰、基线长度和角度标准差。无效解保留状态和时间，
角度为空；接收机报告的零角度与无数据不同。

方向为 ANT1 → ANT2，相对真北顺时针，不是 RMC 运动航向，也不提供完整横滚姿态。
定向和位置 RTK/CORS 解状态独立，不应以位置 FIX 替代定向有效性。
浮点解不保证高精度，应结合标准差和天线安装情况判断。

离线解析器不判断实时新鲜度。显示端应检查报告时间、输出延迟和接收时刻，
收到无效解、断流、gap、断开连接或超时后立即废弃旧角度。
只读监控不会抢占单线主机或自动切换通信模式；USB 原始流未启用时应明确报告。
