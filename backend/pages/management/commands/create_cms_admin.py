import os
from django.core.management.base import BaseCommand, CommandError
from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError
from django.db import transaction


class Command(BaseCommand):
    help = 'Create a CMS Administrator without technical superuser or staff access.'

    @transaction.atomic
    def handle(self, *args, **options):
        username = os.environ.get('CMS_BOOTSTRAP_USERNAME','').strip()
        password = os.environ.get('CMS_BOOTSTRAP_PASSWORD','')
        if not username or not password:
            raise CommandError('Use database-local.ps1 -CreateCmsAdmin to enter credentials locally.')
        if get_user_model().objects.filter(username=username).exists():
            raise CommandError('Username already exists. No account was changed.')
        user = get_user_model()(username=username)
        try:
            validate_password(password,user)
        except ValidationError as exc:
            raise CommandError('; '.join(exc.messages)) from exc
        user.set_password(password)
        user.save()
        user.groups.add(Group.objects.get_or_create(name='Administrator')[0])
        self.stdout.write(self.style.SUCCESS('CMS Administrator created. No PostgreSQL credentials or technical superuser permissions were changed.'))
