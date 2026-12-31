"""Run the API over HTTPS with the app certificate (dev launcher).

Usage: python scripts/run_backend.py [--local]

Starts on https://0.0.0.0:<port>, so the desktop and phones on the same Wi-Fi can
connect. The port comes from API_PORT in backend/.env (default 8443, see
backend/app/config.py). With --local it binds 127.0.0.1 only (this PC only).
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
    args = parser.parse_args()

    import uvicorn

    from app.config import settings
    from app.main import app
    from app.security.certs import default_data_dir, ensure_certificate

    cert_path, key_path, fingerprint = ensure_certificate(default_data_dir())
    host = "127.0.0.1" if args.local else "0.0.0.0"
    port = settings.api_port
    print(f"https://{host}:{port}")
    print(f"certificate: {cert_path}")
    print(f"fingerprint: {fingerprint}")
    if args.local:
        print("Local mode: this PC only. Phones cannot connect.")
    else:
        print("Wi-Fi mode: the desktop and phones on the same Wi-Fi can connect.")
    uvicorn.run(
        app,
        host=host,
        port=port,
        ssl_certfile=str(cert_path),
        ssl_keyfile=str(key_path),
        log_level="info",
    )


if __name__ == "__main__":
    main()
