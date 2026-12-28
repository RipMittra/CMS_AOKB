from django.apps import AppConfig
from django.db import transaction
from django.db.models.signals import post_save, post_delete


def publication_changed(sender, using, **kwargs):
    if sender._meta.app_label in ('pages', 'nsi'):
        from .public_cache import invalidate
        transaction.on_commit(invalidate, using=using, robust=True)


class Protection(AppConfig):
    name = 'production'

    def ready(self):
        # A fresh deployment must never use JSON produced by a previous release.
        import sys
        if sys.argv[0].endswith('gunicorn'):
            from .public_cache import invalidate
            invalidate()
        for signal in (post_save, post_delete):
            signal.connect(publication_changed, dispatch_uid='aokb.public.invalidate')
