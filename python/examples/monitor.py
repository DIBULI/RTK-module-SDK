"""Read-only monitor. Location is printed to your terminal, never uploaded by SDK."""
import argparse
import time
from rtk_module import Client

parser = argparse.ArgumentParser()
parser.add_argument("serial", nargs="?")
parser.add_argument("--seconds", type=int, default=20)
args = parser.parse_args()
if not args.serial:
    print(Client.list_devices())
else:
    if not 1 <= args.seconds <= 86400:
        parser.error("--seconds must be 1..86400")
    try:
        with Client(args.serial) as client:
            print(client.get_version())
            print(client.get_status())
            print(client.get_gnss_init())
            deadline = time.monotonic() + args.seconds
            while time.monotonic() < deadline:
                for event in client.read_events(250):
                    if event.type == "position":
                        print(event.position)
                    elif event.type in ("gap", "status", "usb_stats"):
                        print(event)
    except KeyboardInterrupt:
        pass
