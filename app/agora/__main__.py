"""Start Agora:  python -m agora

By default only this computer can open it. With --phone, other devices on
the same network can open it too, once they type the code shown in Settings
for all projects on this computer.
"""

import argparse
import socket

import uvicorn

from . import config


def _address_on_the_network() -> str:
    try:
        with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
            s.connect(("10.255.255.255", 1))
            return s.getsockname()[0]
    except OSError:
        return "this computer's address"


def main() -> None:
    parser = argparse.ArgumentParser(prog="agora", description="Start Agora.")
    parser.add_argument("--phone", action="store_true",
                        help="let other devices on the same network open Agora")
    parser.add_argument("--port", type=int, default=8765)
    args = parser.parse_args()

    host = "0.0.0.0" if args.phone else "127.0.0.1"
    print(f"Agora keeps its data in {config.home()}")
    print(f"Model provider: {config.provider_name()}")
    print(f"On this computer, open  http://127.0.0.1:{args.port}")
    if args.phone:
        print(f"On your phone, open     http://{_address_on_the_network()}:{args.port}")
        from . import db, devices
        db.setup()
        print(f"A new device types this code once: {devices.code()}")
    uvicorn.run("agora.web:app", host=host, port=args.port, log_level="warning")


if __name__ == "__main__":
    main()
