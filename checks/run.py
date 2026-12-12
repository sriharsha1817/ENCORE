"""Run Chromium against an isolated local instance, without touching real records."""

import os, secrets, subprocess, sys, tempfile, time
from pathlib import Path
from urllib.request import urlopen

with tempfile.TemporaryDirectory() as temp:
    env = dict(
        os.environ,
        DB_PATH=str(Path(temp) / "qa.sqlite"),
        SAMPLE="1",
        ADMIN_PASSWORD=secrets.token_hex(16),
        PUBLIC_BASE_URL="http://127.0.0.1:8098",
        BASE_URL="http://127.0.0.1:8098",
    )
    server = subprocess.Popen(
        [
            sys.executable,
            "-m",
            "uvicorn",
            "api:app",
            "--port",
            "8098",
            "--log-level",
            "warning",
        ],
        env=env,
    )
    try:
        for attempt in range(50):
            if server.poll() is not None:
                raise RuntimeError("Server failed to start")
            try:
                with urlopen(env["BASE_URL"], timeout=1):
                    break
            except OSError:
                time.sleep(0.2)
        subprocess.run([sys.executable, "checks/browser.py"], env=env, check=True)
    finally:
        server.terminate()
        server.wait()
