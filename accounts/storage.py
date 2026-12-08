"""Durable, small profile-photo storage for ephemeral hosting."""
from django.core.files.base import ContentFile
from django.core.files.storage import Storage
from django.urls import reverse


class DatabaseMediaStorage(Storage):
    def _open(self, name, mode='rb'):
        from .models import StoredMedia
        try:
            item = StoredMedia.objects.get(pk=name)
        except StoredMedia.DoesNotExist:
            raise FileNotFoundError(name)
        return ContentFile(bytes(item.data), name=name)

    def _save(self, name, content):
        from .models import StoredMedia
        data = content.read()
        if len(data) > 2 * 1024 * 1024:
            raise ValueError('Profile photo exceeds 2 MB.')
        StoredMedia.objects.create(name=name, data=data)
        return name

    def exists(self, name):
        from .models import StoredMedia
        return StoredMedia.objects.filter(pk=name).exists()

    def delete(self, name):
        from .models import StoredMedia
        StoredMedia.objects.filter(pk=name).delete()

    def size(self, name):
        from .models import StoredMedia
        return len(StoredMedia.objects.get(pk=name).data)

    def url(self, name):
        return reverse('profile_media', kwargs={'name': name})
