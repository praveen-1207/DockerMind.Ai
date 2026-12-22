"""Run an end-to-end local API check without touching existing workspaces."""
import os
import socket
import subprocess
import tempfile
import threading
import time
from pathlib import Path

import uvicorn


def main():
    root = Path(__file__).resolve().parents[1]
    with tempfile.TemporaryDirectory() as workspace, socket.socket() as sock:
        os.environ["DOCKMIND_WORKSPACE_DIR"] = workspace
        sock.bind(("127.0.0.1", 0))
        server = uvicorn.Server(uvicorn.Config("backend.app.main:app", log_level="warning"))
        thread = threading.Thread(target=server.run, kwargs={"sockets": [sock]}, daemon=True)
        thread.start()
        try:
            for _ in range(200):
                if server.started:
                    break
                time.sleep(.05)
            if not server.started:
                raise RuntimeError("Test API did not start")
            subprocess.run(
                ["node", "--import", "tsx", "workflow.test.ts"],
                cwd=root / "frontend", timeout=60, check=True,
                env=dict(os.environ, TEST_API_PORT=str(sock.getsockname()[1])),
            )
        finally:
            server.should_exit = True
            thread.join(timeout=5)


if __name__ == "__main__":
    main()
