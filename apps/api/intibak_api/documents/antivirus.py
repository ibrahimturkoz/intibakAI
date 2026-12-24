import socket
import struct
from dataclasses import dataclass

_CHUNK = 64 * 1024
_MAX_RESPONSE = 4096


class ScannerUnavailableError(RuntimeError):
    """clamd could not give a verdict. Callers must fail closed."""


@dataclass(frozen=True)
class ScanResult:
    clean: bool
    signature: str | None = None


def parse_clamd_reply(reply: str) -> ScanResult:
    body = reply.strip().removeprefix("stream:").strip()
    if body == "OK":
        return ScanResult(clean=True)
    if body.endswith("FOUND"):
        return ScanResult(clean=False, signature=body.removesuffix("FOUND").strip()[:128])
    raise ScannerUnavailableError("clamd returned an error")


class ClamdScanner:
    """Minimal clamd INSTREAM client (no shell-out, no temp files)."""

    def __init__(self, host: str, port: int, timeout: float = 60.0) -> None:
        self._address = (host, port)
        self._timeout = timeout

    def _connect(self) -> socket.socket:
        try:
            return socket.create_connection(self._address, timeout=self._timeout)
        except OSError as exc:
            raise ScannerUnavailableError("clamd is unreachable") from exc

    def ping(self) -> bool:
        try:
            with self._connect() as conn:
                conn.sendall(b"zPING\0")
                return self._read(conn) == "PONG"
        except (ScannerUnavailableError, OSError):
            return False

    def scan(self, data: bytes) -> ScanResult:
        try:
            with self._connect() as conn:
                conn.sendall(b"zINSTREAM\0")
                for start in range(0, len(data), _CHUNK):
                    chunk = data[start : start + _CHUNK]
                    conn.sendall(struct.pack("!L", len(chunk)) + chunk)
                conn.sendall(struct.pack("!L", 0))
                reply = self._read(conn)
        except OSError as exc:
            raise ScannerUnavailableError("clamd connection failed") from exc
        return parse_clamd_reply(reply)

    @staticmethod
    def _read(conn: socket.socket) -> str:
        buffer = b""
        while b"\0" not in buffer and len(buffer) < _MAX_RESPONSE:
            part = conn.recv(1024)
            if not part:
                break
            buffer += part
        return buffer.split(b"\0", 1)[0].decode("utf-8", errors="replace")
