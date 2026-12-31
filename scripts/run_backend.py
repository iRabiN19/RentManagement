"""Run the API over HTTPS with the app certificate (dev launcher).

Usage: python scripts/run_backend.py [--lan]

Starts on https://127.0.0.1:8443 by default (this PC only).
With --lan it binds 0.0.0.0 so paired phones on the same Wi-Fi can reach it.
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
        "--lan", action="store_true", help="bind all network addresses for phones"
    )
    parser.add_argument("--port", type=int, default=8443, help="HTTPS port (default 8443)")
    args = parser.parse_args()

    import uvicorn

    from app.main import app
    from app.security.certs import default_data_dir, ensure_certificate

    cert_path, key_path, fingerprint = ensure_certificate(default_data_dir())
    host = "0.0.0.0" if args.lan else "127.0.0.1"
    print(f"https://{host}:{args.port}")
    print(f"certificate: {cert_path}")
    print(f"fingerprint: {fingerprint}")
    if args.lan:
        print("LAN mode: phones on the same Wi-Fi can connect on this port.")
    else:
        print("Loopback only. Use --lan when pairing a phone.")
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
