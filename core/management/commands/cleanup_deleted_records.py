"""
Management command to cleanup old soft-deleted records.
Usage:
    python manage.py cleanup_deleted_records --days 90
    python manage.py cleanup_deleted_records --days 90 --dry-run
"""

from django.core.management.base import BaseCommand, CommandError
from django.utils import timezone
from datetime import timedelta
from django.apps import apps
from django.contrib.contenttypes.models import ContentType


class Command(BaseCommand):
    help = 'Cleanup old soft-deleted records from the database'

    def add_arguments(self, parser):
        parser.add_argument(
            '--days',
            type=int,
            default=90,
            help='Number of days after which deleted records should be removed (default: 90)'
        )
        parser.add_argument(
            '--models',
            nargs='+',
            type=str,
            help='Specific models to cleanup (e.g., people.Student finance.Invoice). If not provided, all models with soft delete will be processed.'
        )
        parser.add_argument(
            '--dry-run',
            action='store_true',
            help='Show what would be deleted without actually deleting'
        )
        parser.add_argument(
            '--include-audit-logs',
            action='store_true',
            help='Include audit logs in cleanup (NOT RECOMMENDED - audit logs should be immutable)'
        )

    def handle(self, *args, **options):
        days = options['days']
        dry_run = options['dry_run']
        specific_models = options.get('models', [])
        include_audit_logs = options['include_audit_logs']
        
        cutoff_date = timezone.now() - timedelta(days=days)
        
        self.stdout.write(
            self.style.SUCCESS(
                f'Looking for soft-deleted records older than {days} days (before {cutoff_date.date()})'
            )
        )
        
        if dry_run:
            self.stdout.write(
                self.style.WARNING('DRY RUN MODE - No records will be deleted')
            )
        
        # Get all models that have soft delete fields
        models_to_process = []
        
        if specific_models:
            # Process specific models
            for model_path in specific_models:
                try:
                    app_label, model_name = model_path.split('.')
                    model = apps.get_model(app_label, model_name)
                    models_to_process.append(model)
                except (ValueError, LookupError) as e:
                    self.stdout.write(
                        self.style.ERROR(f'Invalid model path: {model_path} - {e}')
                    )
        else:
            # Auto-detect models with soft delete
            for model in apps.get_models():
                # Skip audit logs unless explicitly requested
                if model._meta.label == 'audit.ActionLog' and not include_audit_logs:
                    continue
                
                # Check if model has soft delete fields
                field_names = [f.name for f in model._meta.fields]
                if 'deleted_at' in field_names and 'deleted_by' in field_names:
                    models_to_process.append(model)
        
        total_deleted = 0
        
        for model in models_to_process:
            model_name = model._meta.label
            
            # Get deleted records older than cutoff
            deleted_qs = model.all_objects.filter(
                deleted_at__isnull=False,
                deleted_at__lt=cutoff_date
            )
            
            count = deleted_qs.count()
            
            if count == 0:
                continue
            
            self.stdout.write(f'\nProcessing {model_name}...')
            self.stdout.write(f'  Found {count} records to delete')
            
            if dry_run:
                # Show sample of what would be deleted
                for obj in deleted_qs[:5]:
                    self.stdout.write(
                        self.style.WARNING(
                            f'    Would delete: {obj} (deleted on {obj.deleted_at.date()})'
                        )
                    )
                if count > 5:
                    self.stdout.write(f'    ... and {count - 5} more')
                
                total_deleted += count
            else:
                # Actually delete
                deleted_count = 0
                for obj in deleted_qs:
                    try:
                        obj.hard_delete()
                        deleted_count += 1
                    except Exception as e:
                        self.stdout.write(
                            self.style.ERROR(
                                f'    Error deleting {obj}: {str(e)}'
                            )
                        )
                
                self.stdout.write(
                    self.style.SUCCESS(f'  Deleted {deleted_count} records')
                )
                total_deleted += deleted_count
        
        self.stdout.write('\n' + '='*50)
        if dry_run:
            self.stdout.write(
                self.style.WARNING(
                    f'DRY RUN: Would have deleted {total_deleted} records total'
                )
            )
        else:
            self.stdout.write(
                self.style.SUCCESS(
                    f'Successfully deleted {total_deleted} records total'
                )
            )
