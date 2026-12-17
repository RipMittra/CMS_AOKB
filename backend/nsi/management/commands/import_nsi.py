from pathlib import Path
from django.core.management.base import BaseCommand, CommandError
from nsi.services.parser import OID, MAX_UPLOAD, NsiError, parse_source
from nsi.services.importer import stage

class Command(BaseCommand):
    help = 'Validate or stage the medical nomenclature CSV/ZIP; never activates it.'

    def add_arguments(self, parser):
        parser.add_argument('file', type=Path)
        parser.add_argument('--oid', default=OID)
        parser.add_argument('--version', required=True)
        parser.add_argument('--dry-run', action='store_true')

    def handle(self, *args, **opts):
        path = opts['file']
        try:
            with path.open('rb') as f:
                data = f.read(MAX_UPLOAD+1)
            if opts['dry_run']:
                stats = parse_source(data, path.name, opts['oid'], opts['version']).stats
                self.stdout.write(str(stats))
            else:
                version, stats, created = stage(data, path.name, opts['oid'], opts['version'])
                self.stdout.write(f'version_id={version.pk}, created={created}, {stats}')
        except (NsiError, OSError) as exc:
            raise CommandError(str(exc)) from exc
