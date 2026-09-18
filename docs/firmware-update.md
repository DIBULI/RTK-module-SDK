# C++ USB firmware update

```cpp
auto targets = rtk_module::list_dfu_devices(); // read-only, DFU-only identity check
auto info = rtk_module::validate_firmware(packet); // no USB operation
// Ask the user to confirm the exact target and trusted package first.
auto result = rtk_module::update_firmware(targets.at(selected_index), packet,
    [](std::size_t acknowledged, std::size_t total) { /* progress */ });
if (result.code == 0) {
    // Commit verified. User presses RESET; reconnect runtime to verify version.
}
```

`packet` 是完整 PRGF `.dfu.bin`，不是裸 BIN。校验硬件 ID `0x103c8064`、8..48128 字节应用长度、向量范围和 CRC32。没有签名认证；调用方应验证可信文件来源。

`DfuDevice` 含 UID/bus/address，升级前在打开的同一 USB 句柄上重新验证厂商、产品、序号和 DFU 描述符，禁止同 VID/PID 的未知设备。客户端必须先释放运行时句柄。

只有最终确认 `MANIFEST_WAIT_RESET` 返回 `code=0`；传输 100% 不是完成。`UpdateResult` 含 code/cause/USB 错误/DFU 状态/已确认字节数/write_attempted/commit_attempted/message。
提交开始后的错误返回 `-13`（结果不确定）；不要自动重试。
不发送 reset、detach、CLRSTATUS 或 ABORT；不升级 Bootloader，不自动选择下一个设备，不重试有歧义的写入。
取消回调仅在安全块边界生效，最终提交阶段不可取消。中途取消可能导致应用无法启动，需要重新进入 DFU 并从头重传。
回调在调用线程同步执行，必须快速返回且不得抛异常；调用方应在工作线程执行升级，不阻塞 GUI。

应用模式不能软件强制跳入 DFU。请按 RESET，在 Bootloader 等待窗口内选择、确认升级；超时后需重新进入。
