from intibak_api.config import Settings
from intibak_api.storage.base import ObjectStorage
from intibak_api.storage.local import LocalFileStorage
from intibak_api.storage.s3 import S3Storage


def create_storage(settings: Settings) -> ObjectStorage:
    if settings.storage_backend == "s3":
        return S3Storage(settings)
    if settings.app_env == "production":
        raise ValueError("STORAGE_BACKEND=local is not allowed in production")
    return LocalFileStorage(settings.storage_path)
