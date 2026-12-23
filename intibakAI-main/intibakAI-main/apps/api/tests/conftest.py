import pytest
from cryptography.fernet import Fernet
from intibak_api.crypto.fields import configure_field_encryption


@pytest.fixture(autouse=True)
def _field_encryption_key() -> None:
    configure_field_encryption(Fernet.generate_key().decode("utf-8"))
