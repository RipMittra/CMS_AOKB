import time
from django.core.management.base import BaseCommand
from django.db import close_old_connections, OperationalError, ProgrammingError
from pages.price_import.worker import process_one

class Command(BaseCommand):
    help='Process private PDF imports (one job by default, --loop for a dedicated worker).'

    def add_arguments(self,parser):
        parser.add_argument('--loop',action='store_true')

    def handle(self,*args,**options):
        while True:
            close_old_connections()
            try:
                processed=process_one()
            except (OperationalError,ProgrammingError):
                if not options['loop']: raise
                self.stderr.write('Database unavailable or migrations pending; retry in 10 seconds.')
                time.sleep(10)
                continue
            if not options['loop']:
                self.stdout.write('Job processed.' if processed else 'No queued PDF imports.')
                return
            if not processed: time.sleep(3)
