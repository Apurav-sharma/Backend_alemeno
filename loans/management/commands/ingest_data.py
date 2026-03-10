from django.core.management.base import BaseCommand
from loans.tasks import ingest_data_task

class Command(BaseCommand):
    help = 'Ingests customer and loan data from Excel files into the database'

    def handle(self, *args, **options):
        self.stdout.write('Starting data ingestion task...')
        # Call the celery task asynchronously
        ingest_data_task.delay()
        self.stdout.write(self.style.SUCCESS('Successfully dispatched ingest_data_task to Celery.'))
