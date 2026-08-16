"""Django management command to seed cafe tables."""

from django.core.management.base import BaseCommand

from tables.models import CafeTable, TableStatus


class Command(BaseCommand):
    help = 'Seed the database with cafe tables'

    def handle(self, *args, **options):
        tables_data = [
            {'table_number': 1, 'capacity': 2, 'location': 'Window Seat'},
            {'table_number': 2, 'capacity': 2, 'location': 'Window Seat'},
            {'table_number': 3, 'capacity': 4, 'location': 'Center'},
            {'table_number': 4, 'capacity': 4, 'location': 'Center'},
            {'table_number': 5, 'capacity': 4, 'location': 'Corner'},
            {'table_number': 6, 'capacity': 6, 'location': 'Main Room'},
            {'table_number': 7, 'capacity': 6, 'location': 'Main Room'},
            {'table_number': 8, 'capacity': 2, 'location': 'Counter'},
        ]

        created_count = 0
        for table_data in tables_data:
            table, created = CafeTable.objects.get_or_create(
                table_number=table_data['table_number'],
                defaults={
                    'capacity': table_data['capacity'],
                    'location': table_data['location'],
                    'status': TableStatus.AVAILABLE,
                    'is_active': True,
                },
            )
            if created:
                created_count += 1
                self.stdout.write(
                    self.style.SUCCESS(
                        f'✓ Created Table {table.table_number} '
                        f'(capacity: {table.capacity}, location: {table.location})'
                    )
                )
            else:
                self.stdout.write(f'• Table {table.table_number} already exists')

        self.stdout.write(
            self.style.SUCCESS(f'\nSeeding complete: {created_count} new tables created.')
        )
