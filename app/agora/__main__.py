"""Start Agora:  python -m agora

By default only this computer can open it. With --phone, other devices on
the same network can open it too, once they type the code shown in Settings
for all projects on this computer.
"""

import argparse
import os
import socket
import subprocess
import sys

import uvicorn

from . import config


def _address_on_the_network() -> str:
    try:
        with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
            s.connect(("10.255.255.255", 1))
            return s.getsockname()[0]
    except OSError:
        return "this computer's address"


def _keep_running() -> None:
    """Run Agora as a process below this one, and start it again whenever it ends
    asking for that: the Assistant changed Agora's code. Anything else ends it."""
    while True:
        try:
            code = subprocess.call([sys.executable, "-m", "agora", *sys.argv[1:]], env={**os.environ, "AGORA_CHILD": "1"})
        except KeyboardInterrupt:
            return
        if code != 3:
            return
        print("Agora's code changed. Starting again.")


def main() -> None:
    parser = argparse.ArgumentParser(prog="agora", description="Start Agora.")
    parser.add_argument("--phone", action="store_true",
                        help="let other devices on the same network open Agora")
    parser.add_argument("--port", type=int, default=8765)
    parser.add_argument("--once", action="store_true",
                        help="do not start Agora again by itself after the Assistant changes its code")
    args = parser.parse_args()

    os.environ["AGORA_PORT"] = str(args.port)
    if not os.environ.get("AGORA_CHILD") and not args.once:
        return _keep_running()                 # Agora runs below this, and is started again when it asks to be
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
