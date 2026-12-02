# SDK API 与数据定义

两种语言的方法名称相同，C++命名空间 `rtk_module`，Python模块 `rtk_module`。
公开C++声明为 `sdk/cpp/include/rtk_module/sdk.hpp`；Python类型为 `sdk/python/src/rtk_module/types.py`。

## Client

|方法|C++返回|Python返回|作用|
|---|---|---|---|
|`Client::list_devices()` / `Client.list_devices()`|`vector<DeviceInfo>`|`list[DeviceInfo]`|只列桥接运行应用；不列DFU/诊断应用|
|`Client(serial, bus=0, address=0)`|构造对象|构造对象|严格校验身份后独占接口；多个同UID必须指定bus/address|
|`get_version(component)`|`Version`|`Version`|默认application，可选bootloader；读取版本而非刷写|
|`get_status()`|`Status`|`Status`|即时状态快照|
|`get_cors_config()`|`PublicCorsConfig`|同名类型|无密码的当前配置|
|`get_gnss_init()`|`GnssInit`|同名类型|当前固件使用USB控制查询；旧固件回退至Bulk快照，最多2.5秒|
|`get_gnss_version()`|`GnssVersion`|同名类型|只读接收机型号与固件版本缓存；SDK 0.2.3+、Device 应用 0.2.5+|
|`get_gnss_capabilities()`|`GnssCapabilities`|同名类型|接收机身份有效性、新鲜度和双天线定向能力，不代表定向解有效|
|`configure_cors(config, allow_gga)`|`PublicCorsConfig`|同名类型|能力检查→generation+1→一次写入→公开配置读回验证|
|`disable_cors()`|`PublicCorsConfig`|同名类型|下发禁用清空配置，generation+1|
|`get_positioning_status()`|`PositioningStatus`|同名类型|GNSS/RTK 芯片控制确认状态、差分门控和STM32运行时间|
|`get_communication_status()`|`CommunicationStatus`|同名类型|读取实际/目标模式及RMC计数；不切换模式、不公开单线协议|
|`set_communication_mode(mode, timeout_ms=1000)`|`CommunicationStatus`|同名类型|显式选择单线或USB模式并回读确认；仅RAM生效，旧固件不支持时不写入|
|`stop_positioning(timeout_ms=5000)`|`PositioningStatus`|同名类型|真正停RTK解算，保留GNSS授时和RAM账号|
|`start_positioning(allow_gga=false, timeout_ms=5000)`|`PositioningStatus`|同名类型|启用GNSS/RTK 芯片 RTK，确认后恢复已配置CORS|
|`read_events(timeout_ms=1000)`|`vector<Event>`|`list[Event]`|读取已接收的一批USB包；可能产生0到多个事件|
|`close()`|`void`|`None`|释放USB；不会停用模块自主CORS|

组件：C++ `Component::application/bootloader`；Python `Component.APPLICATION/BOOTLOADER`。
SDK不自动配置USB、不detach其他驱动、不自动重连，避免改变正在运行的设备。
`serial` 必须是 24 个大写十六进制字符。`bus=0,address=0` 表示仅按序列号选择；
指定地址时，`bus` 范围为 0–255、`address` 为 1–127，按两者精确匹配。
macOS 枚举出的 `bus=0` 是有效总线，不能将它单独当作通配符；
`bus>0,address=0` 仍是无效参数。DFU 升级始终要求精确枚举地址，不允许 `0/0`。
不支持一个对象多线程并发；接口独占由libusb/OS实现，Windows尚未验收，不承诺跨平台相同的进程仲裁。
`get_gnss_init()`在当前固件使用0x54控制查询，无须切换USB数据模式。
只有旧固件不支持时才等待Bulk快照；等待期间读到的其他事件会保留。
`read_events()`需要明确选择USB数据模式；单线模式返回 `BUSY`，不会自行切换。
模式切换是数据连续性的边界，应丢弃未完成的报文，避免跨模式拼接。
Client 打开期间，内部 USB 接收线程持续排队只读传输；`read_events()` 的等待超时不会取消设备端点传输。
主机接收队列上限为 1 MiB；应用长时间不读取造成队列溢出时，会丢弃最早的完整 USB 块，并报告
`gap` / `host_buffer_overflow`，重置解析器而不拼接不连续数据。请持续调用 `read_events()`。
关闭 Client 会取消并回收电脑端的传输，不重置设备、不改通信模式，也不发送接收机配置。
同一个 Client 的公开方法仍需由应用串行调用；没有新增应用层后台回调接口。
仅旧固件的Bulk查询回退占用4096事件缓存；此路径超时未收到PGI1报UNSUPPORTED。
缓存事件仍可读取，不会悄悄丢弃或要求重刷固件。

## 数据类型

### GNSS / RTK 接收机版本

`get_gnss_version()` 返回初始化期间通过 CRC 校验的接收机版本缓存。
SDK 0.2.7 起，`model` 返回经校验的实际接收机型号，例如 `UM980` 或 `UM982`；
无有效身份时为空，不按有无定向报文猜测型号。`firmware` 为接收机实际固件版本，
不同于 Device 应用的 `get_version()`。
`valid=false` 表示尚未取得合法 VERSION，两个字符串为空。
`received_uptime_ms` 为取得版本时的 Device 运行时间；`receiver_age_ms` 是最近有效
GGA/RMC 或 VERSION 距今的毫秒数，未取得版本时为 null；32 位运行时间按模回绕。
`receiver_fresh` 表示有效回复不超过 3 秒，并非周期重读版本字符串。
接收机掉线期间缓存可能暂时保留且标记不新鲜，重新初始化会清空缓存。
查询只读 USB 缓存，不额外发送 VERSION、不更改 GNSS/RTK 芯片/CORS 配置，不中断数据流。
旧固件返回 `UNSUPPORTED`，不可当作空版本或查询成功。

```cpp
auto receiver = client.get_gnss_version();
if (receiver.valid) std::cout << receiver.model << " " << receiver.firmware;
```

```python
receiver = client.get_gnss_version()
if receiver.valid:
    print(receiver.model, receiver.firmware, receiver.receiver_fresh)
```

新增独立类型/方法，不改变 `Version`、`GnssInit`、`Event` 的布局或已有流格式。
使用新接口时必须同时更新 SDK 头文件/Python 包和共享库。

### 双天线定向

`heading` 事件保留原始 `sentence` 与 `checksum_valid`；使用
`parse_heading(event.sentence)` 获取 `Heading`。无有效解不提供角度；
断流、超时或 `gap` 后须清除应用缓存。详见[定向接口](heading.md)。

### PositionAccuracy（新增，SDK 0.2.2+）

`parse_position_accuracy(sentence)` 从原始 NMEA 事件解析接收机 GST 1σ 精度估计。
不改变旧 `Position`/`Event` 布局，不推算 FIX 成功概率。需要按 UTC/talker 与 GGA 配对；
缺少精度时返回空值而不是零。字段、初始化要求和 C++/Python 示例见
[GNSS/RTK 精度估计](position-accuracy.md)。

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
单线模式下未连接Sensor Board时，`gnss_upstream_drops`可以增加，不代表USB或4G链路错误。
应用0.2.3+的USB模式不填充该单线队列；PA2 RMC丢弃单独计入 `rmc_dropped`。

### CommunicationStatus

详见[通信模式](communication-modes.md)。`active` / `target`：0 SINGLE_WIRE、1 USB。
此外包括 `pa2_baud`、`nominal_rmc_hz`、`switches`、`rmc_queued`、`rmc_dropped`、
可空 `usb_sof_age_ms`。**单线模式协议暂不对外提供**，查询不会发送 PA2 命令。
SDK 0.2.8 支持 USB active 模式的 `pa2_baud=9600`（应用1.0.4+），并兼容旧应用的
`1000000`；单线 active 模式仍要求 `1000000`。该值是 DATA/PA2 UART 速率，不是
USB 速率；切换过程中按 active 而非 target 判断。未知速率和畸形状态仍报协议错误。

### 运行时间和流量

`uptime_ms` 是STM32本次上电/复位后的运行时间，与卫星UTC无关，不是GNSS/RTK 芯片自身上电时间。
C++ `status.uptime_seconds()` / Python `status.uptime_seconds` 返回秒（含小数）。
当前线上字段为u32毫秒，约49.71天回绕一次；长时间监控须连续采样展开回绕并识别重启，
不能把回绕当作断电或把累计值当作Unix时间。
`network_bytes` 是从CORS TCP连接读到的累计字节，含HTTP/ICY响应头，不含蜂窝/TCP协议开销；
不是4G运营商计费流量。`rtcm_frames` 为CRC有效的完整RTCM3帧数，计数同样在STM32重启后清零。

### PositioningStatus

新增独立查询，不修改原 `Status` / `Position` / PUS1 记录布局。
`state`：0 UNKNOWN、1 STARTING、2 RUNNING、3 STOPPING、4 STOPPED、5 ERROR；
C++ `PositioningState::running` 等枚举，Python `PositioningState.RUNNING` 等枚举与整数可比较。
`error`：0无、1应答超时、2GNSS/RTK 芯片拒绝、3接收机断连/失去确认、4启动期间CORS配置被改变。
其余字段：`corrections_allowed`、`gnss_ready`、`requested_enabled`、`managed`、
`cors_configured_enabled`、独立控制 `generation`、`cors_generation`、`uptime_ms`；
也提供与Status相同的秒单位访问方法。
`RUNNING`表示命令已确认、允许RTK运算，不承诺FLOAT/FIX；`STOPPED`表示GNSS/RTK 芯片已确认停RTK，
不表示关闭GNSS单点定位或授时。首次显式操作前为UNKNOWN，不从GGA质量猜测引擎状态。
先查询能力，再调用启停接口并等待执行结果。执行超时后先回读状态，不盲目重发。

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

LED编号用于诊断。SDK不把正常差分灯态解释成FIX。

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
|`rtk_position`|独立 ADRNAV 的 `position`、原句 `sentence` 与 CRC 校验；使用 `parse_rtk_navigation()` 获取 UTC、原始解状态、解龄和各轴 1σ|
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
|8|uncertain / UNCERTAIN|CORS或RTK控制结果不确定，不能盲重试；先查询实际状态|

Python库未安装/架构错误还可能抛 `ImportError` / `OSError`，不是设备状态。
SDK不会自动处理固件错误，例如4G断网由STM32状态机重连；主机只读取并上报。

## 两种语言的差异

方法、字段、解析结果和设备行为一致。语言差异：C++用`std::optional`/RAII/`std::vector`，
Python用`None`/dataclass/`with`/list；Python `allow_gga`是关键字参数。
Python依赖原生库，不是纯Python USB驱动；内部ctypes C ABI为私有实现，不承诺作为公共C SDK。
当前没有asyncio/后台采集回调或结构化逐颗卫星表。固件更新已提供 C++ API：
`list_dfu_devices()`、`validate_firmware()`、`update_firmware()`；Python 尚未导出。
升级需专用 DFU Bootloader、可信 PRGF `.dfu.bin`、精确 UID/bus/address 和用户明确确认，
不自动 reset、detach、重试或擦写 Bootloader。100% 字节不代表提交完成，检查 UpdateResult.code==0。
完整升级说明见[二进制 SDK 文档](https://github.com/DIBULI/RTK-module-SDK/blob/master/docs/firmware-update.md)。
