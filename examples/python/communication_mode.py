"""Query or explicitly select the RAM-only mode. No CORS or receiver writes."""
import argparse
from rtk_module import Client, CommunicationMode

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("serial")
parser.add_argument("--mode", choices=("usb", "single-wire"))
parser.add_argument("--single-wire-master-stopped", action="store_true",
                    help="Confirm the single-wire master is stopped before selecting USB")
args = parser.parse_args()
if args.mode == "usb" and not args.single_wire_master_stopped:
    parser.error("Stop the single-wire master first, then use --single-wire-master-stopped")
with Client(args.serial) as client:
    if args.mode is not None:
        mode = CommunicationMode.USB if args.mode == "usb" else CommunicationMode.SINGLE_WIRE
        print(client.set_communication_mode(mode))
    else:
        print(client.get_communication_status())
