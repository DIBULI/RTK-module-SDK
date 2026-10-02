# Communication mode

`Client::get_communication_status()` / `Client.get_communication_status()`
queries the active/target mode, transition counters and USB activity. It is
read-only and does not force a mode switch.

The SDK supports USB only. Single-wire mode and protocol are not supplied as
a transport backend, command interface or firmware-upgrade interface.
Counter values are diagnostics, not confirmation that another device received
or synchronized to the output. See the API reference for field definitions.
