# GNSS / RTK 精度估计（SDK 0.2.2+）

GNSS/RTK 芯片 的 GGA 提供 SINGLE / DGNSS / FLOAT / FIX **解类型**，并不提供 0～100% 的
正确概率。不要用 FIX、卫星数或 HDOP 冒充厘米级精度保证。

应用固件 **0.2.4+** 在 GNSS/RTK 芯片 初始化时新增 `GPGST COM1 0.1`，逐命令检查 ACK，
并通过 `UNILOGLIST` 核对 COM1 七项输出：GGA/RMC/GST 10 Hz，GSA/GSV/GLL/VTG 1 Hz。
COM2/COM3 保持不输出；UART 仍为 460800。不会执行每次开机 SAVECONFIG，
不会为了获取精度重置接收机、开启 CORS 或改变 RTK 启停状态。
初始化就绪仍按 GGA/RMC 的实际 100 ms 周期验证，不要求有 FIX，也不要求 GST 数值非空。

## 接口

新增独立 `PositionAccuracy` 和 `parse_position_accuracy(sentence)`；现有 `Position`、
`Event` 的 C++ 布局以及 USB PUS1 协议不变。输入来自 `type == "nmea"` 的事件。
解析由 SDK 动态库实现，Python 不是另写一套解析器。

| 字段 | 含义 |
| --- | --- |
| `utc`, `talker` | GST 对应的 GGA/GNS UTC 时分秒、报文来源（如 `GN`）；不是完整日期 |
| `latitude_sigma_m` | 北向/纬度误差标准差，米，1σ |
| `longitude_sigma_m` | 东向/经度误差标准差，米，1σ |
| `altitude_sigma_m` | 高程误差标准差，米，1σ |
| `semi_major_sigma_m`, `semi_minor_sigma_m` | 水平误差椭圆半长/半短轴标准差，米 |
| `orientation_deg` | 长轴相对真北的方位角，度 |
| `range_rms_m` | 伪距及差分修正残差 RMS，米；不是位置误差 |

数字缺失为 `std::nullopt` / `None`，不补零。不符合 GST、校验和错误、UTC 非法、
负标准差、NaN/Inf 或字段数量不对时，整个解析返回 `nullopt` / `None`。
这些是**接收机估计**，不是实际误差或成功概率；SDK 不推算“置信度百分比”。

```cpp
for (const auto& event : client.read_events(250)) {
    if (event.type != "nmea" || !event.checksum_valid) continue;
    if (auto accuracy = rtk_module::parse_position_accuracy(event.sentence)) {
        std::cout << rtk_module::to_json(*accuracy) << '\n';
    }
}
```

```python
from rtk_module import parse_position_accuracy
for event in client.read_events(250):
    if event.type == "nmea" and event.checksum_valid:
        accuracy = parse_position_accuracy(event.sentence)
        if accuracy is not None:
            print(accuracy.utc, accuracy.talker,
                  accuracy.latitude_sigma_m, accuracy.longitude_sigma_m,
                  accuracy.altitude_sigma_m)
```

以上只输出带历元的精度记录，不自动与任意“最新位置”配对。使用时必须匹配 GGA 的
**UTC 与 talker**，容许 `.10` 与 `.100` 等等价表示，不容许不同的 100 ms 历元。
GST 可以早于或晚于 GGA；应使用有界缓存，在断档、断连、无效解时清空，按主机单调时间
检查新鲜度，防止午夜或重复时分秒复用旧数据。不要把之前 FIX 的误差赋给当前 SINGLE。

Viewer 使用上述接口，在 GNSS/RTK 各自页面显示当前解的北/东/高 1σ 和误差椭圆，
配对缓存最多 32 条，最长 1.5 秒；没有匹配报文时明确显示“未提供”。
数据集的原始 GNSS、NMEA 和事件文件保留 GST；现有 positions.csv 不增加/伪造位置帧。

依据：[和芯星通 N4 高精度产品指令手册，GST](https://www.unicorecomm.com/assets/upload/file/Unicore_Reference_Commands_Manual_For_N4_High_Precision_Products_V2_CH_R1_6.pdf)。
