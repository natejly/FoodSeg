import socket
from pathlib import Path

import uvicorn

from .app import create_app
from .runner import FakeRunner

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
    # ponytail: only the fake runner exists so far; the Bouchet ssh runner plugs in here.
    runner = FakeRunner(canned=here / "tests" / "fixtures" / "canned")
    print(f"FoodScan server (FAKE cluster runner). In the app, set the server address to {lan_ip()}:{PORT}")
    uvicorn.run(create_app(here / "data", runner), host="0.0.0.0", port=PORT)
