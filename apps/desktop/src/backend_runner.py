"""Run the API in a daemon thread for the packaged app; in dev run uvicorn separately."""

import sys
import threading
import time
from pathlib import Path
from urllib.parse import urlparse

import httpx

from src.config import api_base_url, https_verify

BACKEND_DIR = Path(__file__).resolve().parents[3] / "backend"


def wait_for_health(base_url: str, timeout_seconds: float = 20.0) -> bool:
    """Poll /health twice per second until it answers 200 or the timeout ends."""
    deadline = time.monotonic() + timeout_seconds
    while time.monotonic() < deadline:
        verify = https_verify() if base_url.startswith("https") else True
        try:
            response = httpx.get(
                f"{base_url.rstrip('/')}/api/v1/health", timeout=1.0, verify=verify
            )
            if response.status_code == 200:
                return True
        except httpx.HTTPError:
            pass
        time.sleep(0.5)
    return False


def start_backend_thread(base_url: str | None = None) -> threading.Thread:
    """Start uvicorn in a daemon thread; raise a clear error if the backend is missing."""
    if str(BACKEND_DIR) not in sys.path:
        sys.path.insert(0, str(BACKEND_DIR))
    try:
        import uvicorn

        from app.main import app
    except Exception as exc:
        raise RuntimeError(
            "Cannot start the backend inside the app. In development, run the backend "
            "separately and set RENTAPP_EXTERNAL_BACKEND=1."
        ) from exc

    parsed = urlparse(base_url or api_base_url())
    host = parsed.hostname or "127.0.0.1"
    # Bind to all interfaces so phones on the same LAN can reach the PC.
    # Loopback-only binding would make pairing impossible.
    if host in {"127.0.0.1", "localhost", "::1"}:
        host = "0.0.0.0"
    port = parsed.port or 443
    ssl_args: dict[str, str] = {}
    if parsed.scheme == "https":
        from app.security.certs import default_data_dir, ensure_certificate

        cert_path, key_path, _ = ensure_certificate(default_data_dir())
        ssl_args = {"ssl_certfile": str(cert_path), "ssl_keyfile": str(key_path)}
    config = uvicorn.Config(app, host=host, port=port, log_level="warning", **ssl_args)
    server = uvicorn.Server(config)
    thread = threading.Thread(target=server.run, name="rentapp-backend", daemon=True)
    thread.start()
    return thread
