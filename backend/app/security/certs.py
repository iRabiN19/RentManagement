"""Self-signed certificate for the app's HTTPS listener."""

import hashlib
import ipaddress
import os
import socket
from datetime import datetime, timedelta, timezone
from pathlib import Path

from cryptography import x509
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import ec
from cryptography.x509.oid import NameOID

from app.security.network import lan_ipv4

CERT_DAYS = 3650


def default_data_dir() -> Path:
    override = os.environ.get("RENTAPP_DATA_DIR")
    if override:
        return Path(override)
    return Path(__file__).resolve().parents[2] / "data"


def cert_fingerprint(cert_path: Path) -> str:
    """Return the SHA-256 fingerprint of a PEM certificate as lowercase hex."""
    cert = x509.load_pem_x509_certificate(cert_path.read_bytes())
    return hashlib.sha256(cert.public_bytes(serialization.Encoding.DER)).hexdigest()


def current_fingerprint(data_dir: Path | None = None) -> str | None:
    """Fingerprint of the certificate on disk, or None before the first HTTPS start."""
    base = Path(data_dir) if data_dir else default_data_dir()
    cert_path = base / "certs" / "cert.pem"
    return cert_fingerprint(cert_path) if cert_path.is_file() else None


def _san_entries() -> list[x509.GeneralName]:
    entries: list[x509.GeneralName] = [
        x509.DNSName("localhost"),
        x509.IPAddress(ipaddress.IPv4Address("127.0.0.1")),
    ]
    hostname = socket.gethostname()
    if hostname:
        entries.append(x509.DNSName(hostname))
    lan = lan_ipv4()
    if lan:
        entries.append(x509.IPAddress(ipaddress.IPv4Address(lan)))
    return entries


def ensure_certificate(data_dir: Path) -> tuple[Path, Path, str]:
    """Create the certificate once; reuse it afterwards. Returns cert, key, fingerprint."""
    cert_dir = Path(data_dir) / "certs"
    cert_path = cert_dir / "cert.pem"
    key_path = cert_dir / "key.pem"
    if cert_path.is_file() and key_path.is_file():
        return cert_path, key_path, cert_fingerprint(cert_path)

    cert_dir.mkdir(parents=True, exist_ok=True)
    key = ec.generate_private_key(ec.SECP256R1())
    name = x509.Name(
        [
            x509.NameAttribute(NameOID.COMMON_NAME, "RentApp"),
            x509.NameAttribute(NameOID.ORGANIZATION_NAME, "RentApp"),
            x509.NameAttribute(NameOID.COUNTRY_NAME, "NP"),
        ]
    )
    now = datetime.now(timezone.utc)
    cert = (
        x509.CertificateBuilder()
        .subject_name(name)
        .issuer_name(name)
        .public_key(key.public_key())
        .serial_number(x509.random_serial_number())
        .not_valid_before(now - timedelta(minutes=5))
        .not_valid_after(now + timedelta(days=CERT_DAYS))
        .add_extension(x509.BasicConstraints(ca=True, path_length=None), critical=True)
        .add_extension(x509.SubjectAlternativeName(_san_entries()), critical=False)
        .sign(key, hashes.SHA256())
    )
    key_path.write_bytes(
        key.private_bytes(
            serialization.Encoding.PEM,
            serialization.PrivateFormat.PKCS8,
            serialization.NoEncryption(),
        )
    )
    cert_path.write_bytes(cert.public_bytes(serialization.Encoding.PEM))
    return cert_path, key_path, cert_fingerprint(cert_path)
