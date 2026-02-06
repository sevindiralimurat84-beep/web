from __future__ import annotations

import mimetypes
import os
from django.core.files.base import ContentFile, File
from django.core.files.storage import Storage
from django.utils.crypto import get_random_string
from django.utils.deconstruct import deconstructible

from ozal_online.models import DbMediaFile


@deconstructible
class DatabaseMediaStorage(Storage):
    """
    Media dosyalarını veritabanında (SQLite BLOB) saklayan storage.

    Veri kaybını önlemek için:
    - open() sırasında DB'de yoksa, disk'teki MEDIA_ROOT üzerinden okunabilmesine
      URL routing tarafında fallback sağlanır (views.py).
    """

    def _normalize_name(self, name: str) -> str:
        # Django FileField name'leri forward slash ile gelir; normalize edip saklıyoruz.
        name = name.replace("\\", "/").lstrip("/")
        return name

    def get_available_name(self, name: str, max_length: int | None = None) -> str:
        name = self._normalize_name(name)
        if max_length and len(name) > max_length:
            # Basit kısaltma: dosya adının sonunu koru
            base, ext = os.path.splitext(name)
            keep = max_length - len(ext) - 8  # suffix için pay
            name = f"{base[:max(1, keep)]}{ext}"

        if not DbMediaFile.objects.filter(name=name).exists():
            return name

        base, ext = os.path.splitext(name)
        for _ in range(20):
            candidate = f"{base}_{get_random_string(6)}{ext}"
            if max_length and len(candidate) > max_length:
                candidate = candidate[:max_length]
            if not DbMediaFile.objects.filter(name=candidate).exists():
                return candidate
        # Son çare
        return f"{base}_{get_random_string(10)}{ext}"

    def exists(self, name: str) -> bool:
        name = self._normalize_name(name)
        return DbMediaFile.objects.filter(name=name).exists()

    def size(self, name: str) -> int:
        name = self._normalize_name(name)
        obj = DbMediaFile.objects.only("size").get(name=name)
        return int(obj.size or 0)

    def delete(self, name: str) -> None:
        name = self._normalize_name(name)
        DbMediaFile.objects.filter(name=name).delete()

    def open(self, name: str, mode: str = "rb") -> File:
        name = self._normalize_name(name)
        obj = DbMediaFile.objects.get(name=name)
        return ContentFile(obj.data, name=name)

    def save(self, name: str, content, max_length: int | None = None) -> str:
        name = self.get_available_name(name, max_length=max_length)
        name = self._normalize_name(name)

        # İçerik bytes
        data = content.read()
        size = len(data) if data is not None else 0

        # content-type
        content_type = getattr(content, "content_type", None)
        if not content_type:
            content_type, _ = mimetypes.guess_type(name)
        content_type = content_type or "application/octet-stream"

        DbMediaFile.objects.update_or_create(
            name=name,
            defaults={
                "data": data,
                "size": size,
                "content_type": content_type,
            },
        )
        return name

    def url(self, name: str) -> str:
        # MEDIA_URL altında servis edeceğiz (urls.py'de yakalayıp DB/disk fallback yapacağız)
        from django.conf import settings

        name = self._normalize_name(name)
        return f"{settings.MEDIA_URL}{name}"

