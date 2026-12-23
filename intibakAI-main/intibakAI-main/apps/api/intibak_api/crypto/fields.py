from cryptography.fernet import Fernet, InvalidToken
from sqlalchemy import Text
from sqlalchemy.engine.interfaces import Dialect
from sqlalchemy.types import TypeDecorator

_fernet: Fernet | None = None


class FieldEncryptionError(RuntimeError):
    """Raised when field encryption is used without a configured key."""


def configure_field_encryption(key: str) -> None:
    global _fernet
    if not key:
        _fernet = None
        return
    _fernet = Fernet(key.encode("utf-8"))


def _require_fernet() -> Fernet:
    if _fernet is None:
        raise FieldEncryptionError("FIELD_ENCRYPTION_KEY is not configured")
    return _fernet


def encrypt_field(value: str | None) -> str | None:
    if value is None:
        return None
    token = _require_fernet().encrypt(value.encode("utf-8"))
    return token.decode("utf-8")


def decrypt_field(value: str | None) -> str | None:
    if value is None:
        return None
    try:
        plain = _require_fernet().decrypt(value.encode("utf-8"))
    except InvalidToken as exc:
        raise FieldEncryptionError("Encrypted field could not be decrypted") from exc
    return plain.decode("utf-8")


class EncryptedStr(TypeDecorator[str]):
    impl = Text
    cache_ok = True

    def process_bind_param(self, value: str | None, dialect: Dialect) -> str | None:
        return encrypt_field(value)

    def process_result_value(self, value: str | None, dialect: Dialect) -> str | None:
        return decrypt_field(value)
