"""Storage for source documents; never expose it through MEDIA_URL."""
from pathlib import Path

from django.conf import settings
from django.core.exceptions import ImproperlyConfigured
from django.core.files.storage import FileSystemStorage
from django.utils.deconstruct import deconstructible


@deconstructible
class PrivateSourceStorage(FileSystemStorage):
    def __init__(self):
        root = Path(settings.CMS_PRIVATE_SOURCE_ROOT).resolve()
        media = Path(settings.MEDIA_ROOT).resolve()
        if root == media or root.is_relative_to(media) or media.is_relative_to(root):
            raise ImproperlyConfigured('CMS_PRIVATE_SOURCE_ROOT must be separate from MEDIA_ROOT.')
        super().__init__(location=root, file_permissions_mode=0o600, directory_permissions_mode=0o700)

    def url(self, name):
        raise ValueError('Private source files have no public URL.')


def private_source_storage():
    return PrivateSourceStorage()
