import json
import uuid
from pathlib import Path
from urllib.parse import urlsplit
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction
from django.utils import timezone
from pages.models import MedicalCenter, MedicalDepartment


NAMESPACE = uuid.UUID('783a9b06-1ee3-4a17-9358-d798f8389e65')


def record_id(source_url):
    return uuid.uuid5(NAMESPACE, source_url)


def description_document(ident, summary):
    return {'schemaVersion':2,'blocks':[{
        'id':str(uuid.uuid5(ident, 'description')), 'type':'text', 'name':'Описание',
        'data':{'description':summary}, 'style':{}, 'responsive':{},
    }]}


def load_pilot(batch='pilot'):
    files = {'pilot':'centers_pilot.json', 'territorial':'centers_territorial_2026_11_30.json'}
    if batch not in files:
        raise CommandError('Unknown fixed batch.')
    path = Path(__file__).resolve().parents[2] / 'data' / files[batch]
    data = json.loads(path.read_text(encoding='utf-8'))
    centers = data.get('centers', [])
    if len(centers) != 1 or sum(len(row.get('departments', [])) for row in centers) != 2:
        raise CommandError('Pilot is limited to one center and two departments.')
    seen = set()
    for center in centers:
        for row in [center, *center.get('departments', [])]:
            url = urlsplit(row['source_url'])
            if url.scheme != 'https' or url.netloc != 'aokb28.su' or url.query or url.fragment:
                raise CommandError('Only canonical official source URLs are permitted.')
            if row['source_url'] in seen:
                raise CommandError('Duplicate pilot source.')
            seen.add(row['source_url'])
            if row is not center and not row['source_url'].startswith(center['source_url']):
                raise CommandError('Department source must belong to its center.')
    return data


class Command(BaseCommand):
    help = 'Preview or insert a fixed small pilot; never overwrite records or publish.'

    def add_arguments(self, parser):
        parser.add_argument('--apply', action='store_true')
        parser.add_argument('--batch', choices=['pilot','territorial'], default='pilot')

    @transaction.atomic
    def handle(self, *args, **options):
        data = load_pilot(options['batch'])
        created, skipped, preview = [], [], []
        checked_at = timezone.now()

        def insert(model, row, **extra):
            ident = record_id(row['source_url'])
            # Deterministic IDs make retries safe; edited records are left untouched.
            existing = model.objects.filter(pk=ident).first()
            if existing:
                if existing.source_url != row['source_url']:
                    raise CommandError('Pilot ID conflicts with an existing source.')
                if model is MedicalDepartment and existing.center_id != extra['center'].pk:
                    raise CommandError('Existing department belongs to a different center.')
                skipped.append(str(ident))
                return existing
            slug_scope = {'center':extra['center']} if model is MedicalDepartment else {}
            if model.objects.filter(slug=row['slug'],**slug_scope).exists() or model.objects.filter(source_url=row['source_url']).exists():
                raise CommandError('Existing slug or source requires manual reconciliation; no records changed.')
            obj = model(id=ident, title=row['title'], slug=row['slug'], summary=row['summary'],
                        source_url=row['source_url'], source_checked_at=checked_at,
                        source_note=data['source_note'] + (' Описание и режим работы подразделения требуют уточнения: в полученной странице нет отдельных подтверждённых сведений.' if model is MedicalDepartment and not row['summary'] else ''), content=description_document(ident,row['summary']) if row['summary'] else {'schemaVersion':2,'blocks':[]}, **extra)
            # Unsaved center is an intentional FK in dry-run mode; all other fields are checked.
            obj.full_clean(exclude=['center'] if not options['apply'] and model is MedicalDepartment else None)
            preview.append({'id':str(ident),'type':model._meta.model_name,'title':obj.title,'source_url':obj.source_url})
            if options['apply']:
                obj.save(force_insert=True)
                created.append(str(ident))
            return obj

        for center_row in data['centers']:
            center = insert(MedicalCenter,center_row)
            for row in center_row['departments']:
                insert(MedicalDepartment,row,center=center,hours=row.get('hours',''))
        self.stdout.write(json.dumps({'batch':data['batch'],'applied':options['apply'],
            'created':created,'skipped':skipped,'preview':preview,'published':0},ensure_ascii=False))
