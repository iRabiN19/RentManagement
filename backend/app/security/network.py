"""Find this PC's LAN (Wi-Fi) IPv4 address for phone pairing."""

import socket


def lan_ipv4() -> str | None:
    """Return the PC's LAN IPv4 address, or None when no LAN network is reachable."""
    sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        # UDP connect sends no packets; it only picks the interface of the default route.
        sock.connect(("10.255.255.255", 1))
        address = sock.getsockname()[0]
    except OSError:
        return None
    finally:
        sock.close()
    if address.startswith("127.") or address == "0.0.0.0":
        return None
    return address
