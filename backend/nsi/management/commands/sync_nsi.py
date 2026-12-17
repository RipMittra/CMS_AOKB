from django.core.management.base import BaseCommand, CommandError
from nsi.services.client import NsiClient
from nsi.services.importer import stage
from nsi.services.parser import OID, NsiError, version_key
from nsi.repository import active_dictionary

class Command(BaseCommand):
    help = 'Check or stage a federal version. No automatic activation.'

    def add_arguments(self, parser):
        parser.add_argument('--check-only', action='store_true')

    def handle(self, *args, **opts):
        try:
            client = NsiClient()
            version = client.latest()
            d = active_dictionary()
            if d and d.active_version_id and version_key(version) <= version_key(d.active_version.version):
                self.stdout.write('No newer federal version.')
                return
            if opts['check_only']:
                self.stdout.write(f'Federal version: {version}')
                return
            if d and d.versions.filter(version=version).exists():
                self.stdout.write('Version already staged or imported.')
                return
            data, filename = client.download(version)
            v, stats, created = stage(data, filename, OID, version)
            self.stdout.write(f'version_id={v.pk}, created={created}, {stats}')
        except NsiError as exc:
            raise CommandError(str(exc)) from exc
