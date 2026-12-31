"""Run the API over HTTPS with the app certificate (dev launcher).

Usage: python scripts/run_backend.py [--local]

Starts on https://0.0.0.0:8443, so the desktop and phones on the same Wi-Fi
can connect. With --local it binds 127.0.0.1 only (this PC only).
The certificate is created once under backend/data/certs and reused after that.
"""

import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "backend"))


def main() -> None:
    parser = argparse.ArgumentParser(description="Run the RentApp API over HTTPS.")
    parser.add_argument(
        "--local", action="store_true", help="bind 127.0.0.1 only (this PC only)"
    )
    parser.add_argument(
        "--lan",
        action="store_true",
        help="accepted for older notes; LAN access is the default",
    )
    parser.add_argument("--port", type=int, default=8443, help="HTTPS port (default 8443)")
    args = parser.parse_args()

    import uvicorn

    from app.main import app
    from app.security.certs import default_data_dir, ensure_certificate

    cert_path, key_path, fingerprint = ensure_certificate(default_data_dir())
    host = "127.0.0.1" if args.local else "0.0.0.0"
    print(f"https://{host}:{args.port}")
    print(f"certificate: {cert_path}")
    print(f"fingerprint: {fingerprint}")
    if args.local:
        print("Local mode: this PC only. Phones cannot connect.")
    else:
        print("Wi-Fi mode: the desktop and phones on the same Wi-Fi can connect.")
    uvicorn.run(
        app,
        host=host,
        port=args.port,
        ssl_certfile=str(cert_path),
        ssl_keyfile=str(key_path),
        log_level="info",
    )


if __name__ == "__main__":
    main()
