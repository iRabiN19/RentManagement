"""Certificate helper tests: creation, reuse, fingerprint and SAN entries."""

import hashlib

from cryptography import x509
from cryptography.hazmat.primitives import serialization

from app.security import certs


def test_ensure_certificate_creates_files_and_reuses_them(tmp_path, monkeypatch):
    monkeypatch.setattr(certs, "lan_ipv4", lambda: "192.168.1.23")
    cert_path, key_path, fingerprint = certs.ensure_certificate(tmp_path)
    assert cert_path.is_file()
    assert key_path.is_file()

    cert = x509.load_pem_x509_certificate(cert_path.read_bytes())
    der = cert.public_bytes(serialization.Encoding.DER)
    assert fingerprint == hashlib.sha256(der).hexdigest()
    assert len(fingerprint) == 64

    san = cert.extensions.get_extension_for_class(x509.SubjectAlternativeName).value
    ips = [str(ip) for ip in san.get_values_for_type(x509.IPAddress)]
    names = san.get_values_for_type(x509.DNSName)
    assert "127.0.0.1" in ips
    assert "192.168.1.23" in ips
    assert "localhost" in names
    assert cert.extensions.get_extension_for_class(x509.BasicConstraints).value.ca is True

    assert certs.ensure_certificate(tmp_path) == (cert_path, key_path, fingerprint)


def test_current_fingerprint_none_until_certificate_exists(tmp_path, monkeypatch):
    monkeypatch.setattr(certs, "lan_ipv4", lambda: None)
    assert certs.current_fingerprint(tmp_path) is None
    _, _, fingerprint = certs.ensure_certificate(tmp_path)
    assert certs.current_fingerprint(tmp_path) == fingerprint


def test_ensure_certificate_without_lan_address(tmp_path, monkeypatch):
    monkeypatch.setattr(certs, "lan_ipv4", lambda: None)
    cert_path, _, _ = certs.ensure_certificate(tmp_path)
    cert = x509.load_pem_x509_certificate(cert_path.read_bytes())
    san = cert.extensions.get_extension_for_class(x509.SubjectAlternativeName).value
    ips = [str(ip) for ip in san.get_values_for_type(x509.IPAddress)]
    assert ips == ["127.0.0.1"]
