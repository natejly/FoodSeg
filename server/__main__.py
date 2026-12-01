import socket
import sys
from pathlib import Path

import uvicorn

from .app import create_app
from .runner import BouchetRunner, FakeRunner

PORT = 8765


def lan_ip():
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        s.connect(("10.255.255.255", 1))      # no packet sent; picks the outbound interface
        return s.getsockname()[0]
    except OSError:
        return "127.0.0.1"
    finally:
        s.close()


if __name__ == "__main__":
    here = Path(__file__).parent
    if "--fake" in sys.argv:
        runner, kind = FakeRunner(canned=here / "tests" / "fixtures" / "canned"), "FAKE"
    else:
        runner, kind = BouchetRunner(), "BOUCHET"
    print(f"FoodScan server ({kind} cluster runner). In the app, set the server address to {lan_ip()}:{PORT}")
    uvicorn.run(create_app(here / "data", runner, gpt_assist_allowed="--allow-gpt-assist" in sys.argv), host="0.0.0.0", port=PORT)
