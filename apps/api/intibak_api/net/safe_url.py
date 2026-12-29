"""Allow-list outbound URLs so user or config input cannot trigger SSRF."""

from __future__ import annotations

import ipaddress
from urllib.parse import urlsplit

_BLOCKED_HOSTS = frozenset(
    {
        "localhost",
        "metadata.google.internal",
        "metadata",
    }
)
_BLOCKED_SCHEMES = frozenset({"file", "ftp", "gopher", "dict", "jar"})


class UnsafeUrlError(ValueError):
    """Raised when an outbound URL is not on the allow-list."""


def assert_safe_outbound_url(
    url: str,
    *,
    allowed_hosts: frozenset[str] | None = None,
    allow_private: bool = False,
) -> str:
    parts = urlsplit(url)
    if parts.scheme not in {"http", "https"}:
        raise UnsafeUrlError("outbound URL must be http or https")
    if parts.scheme in _BLOCKED_SCHEMES:
        raise UnsafeUrlError("outbound URL scheme is blocked")
    host = (parts.hostname or "").strip().lower()
    if not host:
        raise UnsafeUrlError("outbound URL host is required")
    if host in _BLOCKED_HOSTS or host.endswith(".localhost"):
        if not allow_private:
            raise UnsafeUrlError("loopback hosts are blocked")
    if allowed_hosts is not None and host not in allowed_hosts:
        raise UnsafeUrlError("outbound host is not allow-listed")
    try:
        address = ipaddress.ip_address(host)
    except ValueError:
        address = None
    if address is not None:
        if address.is_loopback or address.is_link_local or address.is_multicast:
            if not allow_private:
                raise UnsafeUrlError("link-local or loopback addresses are blocked")
        if address.is_private and not allow_private:
            raise UnsafeUrlError("private addresses are blocked")
        if str(address) == "169.254.169.254":
            raise UnsafeUrlError("cloud metadata addresses are blocked")
    return url
