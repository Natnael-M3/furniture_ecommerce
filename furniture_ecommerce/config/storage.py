import mimetypes
from pathlib import Path
from urllib.parse import urljoin

from django.conf import settings
from django.core.files.base import ContentFile
from django.core.files.storage import FileSystemStorage, Storage
from django.db import DatabaseError
from django.utils.deconstruct import deconstructible
from django.utils.encoding import filepath_to_uri


@deconstructible
class DatabaseMediaStorage(Storage):
    """Persist uploaded media in PostgreSQL (and mirror to local disk) across deploys."""

    def _normalize(self, name):
        return (name or "").replace("\\", "/").lstrip("/")

    def _disk_storage(self):
        return FileSystemStorage(location=settings.MEDIA_ROOT, base_url=settings.MEDIA_URL)

    def _model(self):
        from apps.catalog.models import StoredMediaFile

        return StoredMediaFile

    def get_available_name(self, name, max_length=None):
        return super().get_available_name(self._normalize(name), max_length=max_length)

    def _save(self, name, content):
        clean_name = self._normalize(name)
        content.seek(0)
        raw_bytes = content.read()
        content_type = (
            getattr(content, "content_type", None)
            or mimetypes.guess_type(clean_name)[0]
            or "application/octet-stream"
        )

        # Mirror to local disk when writable (e.g., Docker volume or local dev)
        try:
            disk = self._disk_storage()
            saved_disk_name = disk._save(clean_name, ContentFile(raw_bytes, name=clean_name))
            clean_name = self._normalize(saved_disk_name)
        except OSError:
            pass

        StoredMediaFile = self._model()
        try:
            StoredMediaFile.objects.update_or_create(
                name=clean_name,
                defaults={
                    "content": raw_bytes,
                    "content_type": content_type[:120],
                    "size": len(raw_bytes),
                },
            )
        except DatabaseError:
            pass
        return clean_name

    def _open(self, name, mode="rb"):
        clean_name = self._normalize(name)
        StoredMediaFile = self._model()
        try:
            record = StoredMediaFile.objects.filter(name=clean_name).first()
            if record is not None:
                return ContentFile(bytes(record.content), name=clean_name)
        except DatabaseError:
            pass

        disk = self._disk_storage()
        if disk.exists(clean_name):
            return disk._open(clean_name, mode=mode)
        raise FileNotFoundError(f"Media file not found: {clean_name}")

    def exists(self, name):
        clean_name = self._normalize(name)
        if not clean_name:
            return False
        try:
            if self._model().objects.filter(name=clean_name).exists():
                return True
        except DatabaseError:
            pass
        return self._disk_storage().exists(clean_name)

    def delete(self, name):
        clean_name = self._normalize(name)
        if not clean_name:
            return
        try:
            self._model().objects.filter(name=clean_name).delete()
        except DatabaseError:
            pass
        disk_path = Path(settings.MEDIA_ROOT) / clean_name
        if disk_path.exists():
            try:
                disk_path.unlink()
            except OSError:
                pass

    def size(self, name):
        clean_name = self._normalize(name)
        try:
            record = self._model().objects.filter(name=clean_name).only("size").first()
            if record is not None:
                return record.size
        except DatabaseError:
            pass
        return self._disk_storage().size(clean_name)

    def url(self, name):
        clean_name = self._normalize(name)
        return urljoin(settings.MEDIA_URL, filepath_to_uri(clean_name))
