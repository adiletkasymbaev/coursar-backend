"""
Management command to export audit logs to JSON.
Usage:
    python manage.py export_audit_logs --start-date 2024-01-01 --end-date 2024-12-31 --output audit_logs.json
"""

from django.core.management.base import BaseCommand
from django.utils import timezone
from datetime import datetime
import json


class Command(BaseCommand):
    help = 'Export audit logs to JSON file'

    def add_arguments(self, parser):
        parser.add_argument(
            '--start-date',
            type=str,
            required=True,
            help='Start date (YYYY-MM-DD)'
        )
        parser.add_argument(
            '--end-date',
            type=str,
            required=True,
            help='End date (YYYY-MM-DD)'
        )
        parser.add_argument(
            '--output',
            type=str,
            default='audit_logs.json',
            help='Output file path (default: audit_logs.json)'
        )
        parser.add_argument(
            '--entity-type',
            type=str,
            help='Filter by entity type (e.g., Student, Invoice)'
        )
        parser.add_argument(
            '--action',
            type=str,
            help='Filter by action type (e.g., student_created)'
        )
        parser.add_argument(
            '--user-id',
            type=str,
            help='Filter by user ID (UUID)'
        )
        parser.add_argument(
            '--format',
            type=str,
            choices=['json', 'csv'],
            default='json',
            help='Output format (default: json)'
        )

    def handle(self, *args, **options):
        from audit.models import ActionLog
        
        # Parse dates
        try:
            start_date = datetime.strptime(options['start_date'], '%Y-%m-%d')
            end_date = datetime.strptime(options['end_date'], '%Y-%m-%d')
            # Make end_date inclusive (end of day)
            end_date = end_date.replace(hour=23, minute=59, second=59)
        except ValueError as e:
            raise CommandError(f'Invalid date format: {e}')
        
        # Build query
        queryset = ActionLog.objects.filter(
            created_at__gte=start_date,
            created_at__lte=end_date
        ).select_related('user')
        
        # Apply filters
        if options['entity_type']:
            queryset = queryset.filter(entity_type=options['entity_type'])
        
        if options['action']:
            queryset = queryset.filter(action=options['action'])
        
        if options['user_id']:
            queryset = queryset.filter(user_id=options['user_id'])
        
        self.stdout.write(f'Exporting {queryset.count()} audit logs...')
        
        # Export to JSON
        if options['format'] == 'json':
            self._export_json(queryset, options['output'])
        elif options['format'] == 'csv':
            self._export_csv(queryset, options['output'])
        
        self.stdout.write(
            self.style.SUCCESS(
                f'Successfully exported {queryset.count()} logs to {options["output"]}'
            )
        )
    
    def _export_json(self, queryset, output_file):
        """Export logs to JSON file"""
        logs = []
        
        for log in queryset.iterator(chunk_size=100):
            logs.append({
                'id': str(log.id),
                'timestamp': log.created_at.isoformat(),
                'user': {
                    'id': str(log.user.id) if log.user else None,
                    'username': log.user.username if log.user else None,
                    'email': log.user.email if log.user else None,
                } if log.user else None,
                'action': log.action,
                'action_label': log.get_action_display(),
                'entity_type': log.entity_type,
                'entity_id': str(log.entity_id),
                'payload': log.payload,
                'ip_address': log.ip_address,
                'user_agent': log.user_agent,
            })
        
        with open(output_file, 'w', encoding='utf-8') as f:
            json.dump(logs, f, indent=2, ensure_ascii=False)
    
    def _export_csv(self, queryset, output_file):
        """Export logs to CSV file"""
        import csv
        
        with open(output_file, 'w', newline='', encoding='utf-8') as f:
            writer = csv.writer(f)
            
            # Write header
            writer.writerow([
                'ID', 'Timestamp', 'User ID', 'Username', 'Action',
                'Entity Type', 'Entity ID', 'IP Address', 'Payload'
            ])
            
            # Write data
            for log in queryset.iterator(chunk_size=100):
                writer.writerow([
                    str(log.id),
                    log.created_at.isoformat(),
                    str(log.user.id) if log.user else '',
                    log.user.username if log.user else '',
                    log.action,
                    log.entity_type,
                    str(log.entity_id),
                    log.ip_address or '',
                    json.dumps(log.payload) if log.payload else ''
                ])
