# SDK API 与数据定义

两种语言的方法名称相同，C++命名空间 `rtk_module`，Python模块 `rtk_module`。
公开C++声明为 `include/rtk_module/sdk.hpp`；Python类型为 `python/src/rtk_module/types.py`。
下表描述运行时数据接口；固件更新另见 [C++ 升级 API](firmware-update.md)，Python 尚未导出升级接口。

## Client

|方法|C++返回|Python返回|作用|
|---|---|---|---|
|`Client::list_devices()` / `Client.list_devices()`|`vector<DeviceInfo>`|`list[DeviceInfo]`|只列桥接运行应用；不列DFU/诊断应用|
|`Client(serial, bus=0, address=0)`|构造对象|构造对象|严格校验身份后独占接口；多个同UID必须指定bus/address|
|`get_version(component)`|`Version`|`Version`|默认application，可选bootloader；读取版本而非刷写|
|`get_status()`|`Status`|`Status`|即时状态快照|
|`get_cors_config()`|`PublicCorsConfig`|同名类型|无密码的当前配置|
|`get_gnss_init()`|`GnssInit`|同名类型|等待数据流内的下一份初始化快照，最多2.5秒|
|`configure_cors(config, allow_gga)`|`PublicCorsConfig`|同名类型|能力检查→generation+1→一次写入→公开配置读回验证|
|`disable_cors()`|`PublicCorsConfig`|同名类型|下发禁用清空配置，generation+1|
|`read_events(timeout_ms=1000)`|`vector<Event>`|`list[Event]`|处理一个64BUSB包；可能产生0到多个事件|
|`close()`|`void`|`None`|释放USB；不会停用模块自主CORS|

组件：C++ `Component::application/bootloader`；Python `Component.APPLICATION/BOOTLOADER`。
SDK不自动配置USB、不detach其他驱动、不自动重连，避免改变正在运行的设备。
`bus/address`必须一起给或都0；serial必须24个大写十六进制字符。0值表示不使用地址过滤。
不支持一个对象多线程并发；接口独占由libusb/OS实现，Windows尚未验收，不承诺跨平台相同的进程仲裁。
`get_gnss_init()`不是0x54控制传输：当前固件只在Bulk流发送PGI1。
SDK会保留等待期间读到的全部其他事件，后续 `read_events()` 按序返回。
反复查询而不读取事件会触发4096事件缓存上限并报BUSY；持续监控应直接使用 `gnss_init` 事件。
超时未收到PGI1报UNSUPPORTED，缓存事件仍可读取，不会悄悄丢弃或要求重刷固件。

## 数据类型

### Status

- 开关：`gnss_detected`、`nmea_fresh`、`modem_detected`、`pdp_active`、`tcp_connected`、
  `ntrip_accepted`、`configured`、`cors_enabled`。
- 定位：`fix_quality`、`satellites`。卫星数是GGA参与定位数，不是GSV可见卫星总数。
- 网络：`sim`、`pin`、`registration`、`ip`、`port`。
- 业务：`error`、`rtcm_format`、`phase`、`command`、`led_pattern`。
- 时间：`uptime_ms`、`gnss_age_ms`、`nmea_age_ms`、`rtcm_age_ms`；从未收到的age为
  C++ `std::nullopt` / Python `None`（协议0xffffffff）。
- 配置：`generation`、`config_applied`。
- 计数：`gnss_bytes`、`nmea_frames`、`nmea_bad`、`network_bytes`、`rtcm_frames`、
  `rtcm_crc_errors`、`gnss_queued_bytes`、`gnss_sent_bytes`、`gnss_tx_drops`、
  `gnss_upstream_drops`、`uart_errors`、`reconnects`。

计数均为u32，重启归零并允许回绕。`gnss_queued_bytes`是**累计成功入发送队列的字节数**，
不是当前队列长度；`gnss_sent_bytes`是累计写入UART数据寄存器的字节数，不是接收机确认。
`rtcm_frames`增加不保证GNSS成功接收，应同时检查发送丢弃和错误计数。
STM32未连接Sensor Board时，`gnss_upstream_drops`可以增加，不代表USB或4G链路错误。

`sim`：0无卡、1有卡、2未知；`pin`：0未知、1就绪、2需要PIN/PUK。
`registration`：0未注册、1本地、2搜索、3拒绝、4未知、5漫游。
只有1/5意味着注册网络成功，仍需分别检查PDP/TCP/NTRIP/RTCM。

`phase`（当前固件）：0 PROBE、1 ECHO、2 SIM、3 PIN、4 REG、5 CHECK、6 PDP、
7 CLOSE、8 OPEN、9 OPEN_WAIT、10 REQUEST、11 STREAM、12 IDLE。
STREAM包含等待HTTP应答，不等于鉴权已经成功。

`command`：0 NONE、1 AT、2 ECHO、3 SIM、4 PIN、5 REG、6 PDP_QUERY、7 PDP、8 CLOSE、
9 OPEN、10 SEND、11 READ。

固件`error`与SDK异常不同：

|值|固件错误|
|---|---|
|0|OK|
|1|配置非法|
|2/3|4G命令超时/失败|
|4/5|SIM未就绪/未入网|
|6/7|PDP/TCP失败|
|8/9/10/11|HTTP/鉴权/挂载点/不支持的协议|
|12/13/14|RTCM CRC/GNSS发送队列满/UART错误|
|15/16/17|GGA过期/差分过期/AT分帧错误|

LED编号和优先级见 [运行固件](../runtime.md#pc13-灯态)。SDK不把正常差分灯态解释成FIX。

### Position

`quality`对应GGA quality，`solution`映射0 INVALID、1 SINGLE、2 DGNSS、4 FIX、5 FLOAT，
其他合法值为OTHER；SDK不会把FLOAT自动改成FIX。

- `utc`：GGA原始时分秒字符串，不含日期。
- `latitude_deg` / `longitude_deg`：十进制度；南/西为负。
- `altitude_msl_m`：海拔（MSL）；`geoid_separation_m`：大地水准面差。
- `ellipsoid_height_m = altitude_msl_m + geoid_separation_m`：椭球高。
- `satellites`、`hdop`、`differential_age_s`、`station_id`：GGA中的相关字段。

原句须通过NMEA校验才派生位置。quality=0、坐标非法或UTC不合法时不给出坐标/高度；
缺字段用空值，不用0代替。字段单位不为M时不冒充米。SDK不缓存“最后有效位置”冒充当前定位。
GSA/GSV的逐颗卫星、RMC日期速度等目前通过 `nmea` 原句和 `gnss_raw` 交付，未定义结构化专用类型。

### 配置与状态

- `CorsConfig`：`ip`（数字IPv4）、`port`（1..65535）、`mountpoint`、`username`、`password`。
  三段文本各1..63个无空格ASCII字符；mountpoint只允许字母数字及 `_-.`，用户名不能含冒号。
  不支持域名、IPv6或自动备用端点。密码不会出现于公开配置。
- `PublicCorsConfig`：`enabled`、`credentials_present`、`generation`、`ip`、`port`、`mountpoint`、`username`。
- `Version`：`component`（1boot/2app）、`major/minor/patch`、`diagnostic`。
- `GnssInit`：`state/error`、`commands/failures`、`gga_count/rmc_count`、
  `gga_period_ms/rmc_period_ms`、`gnss_baud/modem_baud`。
  state=0启动、1识别、2配置、3回读、4观察、5就绪、6错误、7不支持型号；
  error=0正常、1超时、2拒绝、3输出不匹配、4频率不符。
- `UsbStats`：`session`、`gnss_dropped_bytes`、`rtcm_dropped_bytes`、`gnss_uart_gaps`、
  `gnss_queued`、`rtcm_queued`；最后两项是当前USB缓存字节数。

## Event 与 Decoder

所有事件有 `type`、`channel`、`uptime_ms`。只有对应事件的可选数据有效：

|type|数据|
|---|---|
|`gnss_raw` / `rtcm_raw`|`raw`字节片段，C++ `Bytes` / Python `bytes`|
|`nmea`|`sentence`原句（不带CRLF）、`checksum_valid`|
|`position`|可选 `position: Position`|
|`status`|可选 `status: Status`|
|`cors_config`|可选 `cors_config: PublicCorsConfig`|
|`usb_stats`|可选 `usb_stats: UsbStats`|
|`gnss_init`|可选 `gnss_init: GnssInit`|
|`version`|可选 `version: Version`，流内为应用版本|
|`gap`|`reason=stream/sequence`；sequence时有expected_sequence/received_sequence|

channel=1GNSS、2RTCM、3状态、4公共配置、5USB统计、6初始化、7应用版本。
全局序号缺口用channel=0，表示两个原始流都可能有缺口。
每个metadata事件组合完毕才输出，`uptime_ms`使用首片段时间；数据内部如有uptime以快照字段为准。
USB原始包CRC错误抛PROTOCOL并清空解码器；序号缺口/GAP则显式产生gap事件，并丢弃相关半包。

`Decoder.feed(packet)`仅接受一个完整64字节PUS1包；支持与实时相同的解码、u32序号回绕、
分片和校验。`reset()`清状态。Python另外提供 `close()`/上下文管理；C++通过RAII析构。
C++ `to_json()`可序列化返回类型，原始字节采用 `raw_hex`；Python调用者可用dataclass属性，
原始字节已转换为 `bytes`。没有给含密码的CorsConfig提供JSON序列化接口。

## SDK 异常

|数值|C++ ErrorCode / Python ErrorCode|含义|
|---|---|---|
|1|invalid_argument / INVALID_ARGUMENT|参数、授权或generation无效|
|2|no_device / NO_DEVICE|未发现设备或设备断开|
|3|busy / BUSY|接口被占用|
|4|usb / USB|权限/后端/USB传输错误|
|5|protocol / PROTOCOL|长度、CRC、schema、分片或身份异常|
|6|unsupported / UNSUPPORTED|当前固件/模式不支持该能力|
|7|closed / CLOSED|对象已关闭|
|8|uncertain / UNCERTAIN|CORS写入结果不确定，不能盲重试|

Python库未安装/架构错误还可能抛 `ImportError` / `OSError`，不是设备状态。
SDK不会自动处理固件错误，例如4G断网由STM32状态机重连；主机只读取并上报。

## 两种语言的差异

方法、字段、解析结果和设备行为一致。语言差异：C++用`std::optional`/RAII/`std::vector`，
Python用`None`/dataclass/`with`/list；Python `allow_gga`是关键字参数。
Python依赖原生库，不是纯Python USB驱动；内部ctypes C ABI为私有实现，不承诺作为公共C SDK。
当前没有asyncio/后台采集回调或结构化逐颗卫星表。USB固件升级提供 C++ API（含同步进度/取消回调），Python 层尚未导出，见 [固件更新](firmware-update.md)。
