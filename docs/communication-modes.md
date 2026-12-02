# Communication mode

`Client::get_communication_status()` / `Client.get_communication_status()`
queries the active/target mode, transition counters and USB activity. It is
read-only and does not force a mode switch.

SDK 0.2.8 supports `pa2_baud=9600` in active USB mode (application 1.0.4+)
and the older `1000000` value. Active single-wire mode still uses `1000000`.
During a transition, the rate describes `active`, not `target`. Unknown rates
and malformed replies remain protocol errors.

`pa2_baud` is the DATA/PA2 UART output rate, not USB connection speed. New
firmware emits only GPRMC at 9600/8N1 on DATA in USB mode; the USB raw GNSS
stream is unchanged. The receiver's nominal 10 Hz does not guarantee ten
sentences per second on a 9600 baud output; busy drops are counted separately.

Replace the matching shared library when upgrading; updating Python files
alone does not fix the old SDK's fixed-baud check. No API or ABI change is needed.

Opening USB does not select USB data mode. Stop the DATA single-wire master
before calling `set_communication_mode(CommunicationMode.USB)` in Python or
`set_communication_mode(CommunicationMode::usb)` in C++. USB reset,
deconfiguration or 300 ms without SOF restores single-wire mode; resumed USB
does not automatically select USB data mode again. Closing a Client alone
does not change the mode.

The SDK supports USB only. Single-wire mode and protocol are not supplied as
a transport backend, command interface or firmware-upgrade interface.
Counter values are diagnostics, not confirmation that another device received
or synchronized to the output. See the API reference for field definitions.
