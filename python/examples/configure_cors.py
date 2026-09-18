"""Explicit RAM-only CORS configuration; password is read with getpass."""
import argparse
from getpass import getpass
from rtk_module import Client, CorsConfig

parser = argparse.ArgumentParser()
parser.add_argument("serial")
parser.add_argument("--disable", action="store_true")
parser.add_argument("--ip")
parser.add_argument("--port", type=int)
parser.add_argument("--mountpoint")
parser.add_argument("--username")
parser.add_argument("--allow-gga", action="store_true", help="Allow sending live GNSS position to the specified caster")
args = parser.parse_args()
if args.disable:
    if any(v is not None for v in (args.ip, args.port, args.mountpoint, args.username)) or args.allow_gga:
        parser.error("--disable cannot be combined with configuration arguments")
    with Client(args.serial) as client:
        print(client.disable_cors())
else:
    if not args.allow_gga or not all((args.ip, args.port, args.mountpoint, args.username)):
        parser.error("Require --ip --port --mountpoint --username --allow-gga")
    config = CorsConfig(args.ip, args.port, args.mountpoint, args.username, getpass("CORS password: "))
    with Client(args.serial) as client:
        print(client.configure_cors(config, allow_gga=True))
        print("RAM configuration accepted; check status for NTRIP authentication and RTCM freshness.")
