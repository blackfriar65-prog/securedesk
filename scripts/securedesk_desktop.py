from __future__ import annotations

import asyncio
import socket
import threading
import time
import webbrowser

from securedesk.server.app import run


def find_port() -> int:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
        sock.bind(("127.0.0.1", 0))
        return int(sock.getsockname()[1])


def open_browser(port: int) -> None:
    time.sleep(1)
    webbrowser.open(f"http://127.0.0.1:{port}")


def main() -> None:
    port = find_port()
    threading.Thread(target=open_browser, args=(port,), daemon=True).start()
    asyncio.run(run("127.0.0.1", port))


if __name__ == "__main__":
    main()
