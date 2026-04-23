# Soft Delete & Logging Implementation Guide

## Overview

This guide explains the soft deletion and comprehensive logging system implemented in the backend.

## Features

### 1. Soft Delete
- All models can now support soft deletion
- Deleted records are marked with `deleted_at` timestamp instead of being removed
- Original `delete()` method now performs soft delete by default
- `hard_delete()` method available for permanent deletion
- `restore()` method to recover deleted records
- Automatic filtering of deleted records in queries

### 2. Comprehensive Action Logging
- All user actions are automatically logged
- 40+ action types tracked (create, update, delete, status changes, etc.)
- Request metadata captured (IP, user agent, path, method)
- Before/after data tracked for updates
- Immutable audit trail (logs cannot be modified or deleted)

## Architecture

### Core Components

1. **`core.models.SoftDeleteModel`** - Base model with soft delete support
2. **`core.models.TimestampedModel`** - Base model with timestamps only
3. **`audit.models.ActionLog`** - Enhanced audit log model
4. **`core.middleware.RequestLoggingMiddleware`** - Automatic API request logging
5. **`core.utils.logging`** - Utility functions for manual logging

## Usage

### Adding Soft Delete to a Model

#### Option 1: Inherit from SoftDeleteModel

```python
from core.models import SoftDeleteModel

class Student(SoftDeleteModel):
    last_name = models.CharField(max_length=100)
    first_name = models.CharField(max_length=100)
    # ... other fields
    
    class Meta:
        # Don't forget to update related_name if needed
        pass
```

#### Option 2: Add Fields Manually

```python
from core.models import SoftDeleteManager

class Student(models.Model):
    # Add manager
    objects = SoftDeleteManager()
    all_objects = models.Manager()
    
    # Add soft delete fields
    deleted_at = models.DateTimeField(null=True, blank=True)
    deleted_by = models.ForeignKey(
        'accounts.User',
        on_delete=models.SET_NULL,
        null=True,
        blank=True
    )
    
    # Override delete method
    def delete(self, using=None, keep_parents=False, request_user=None):
        from django.utils import timezone
        self.deleted_at = timezone.now()
        if request_user:
            self.deleted_by = request_user
        self.save(update_fields=['deleted_at', 'deleted_by', 'updated_at'])
    
    def hard_delete(self, *args, **kwargs):
        super().delete(*args, **kwargs)
    
    def restore(self):
        self.deleted_at = None
        self.deleted_by = None
        self.save(update_fields=['deleted_at', 'deleted_by', 'updated_at'])
    
    @property
    def is_deleted(self):
        return self.deleted_at is not None
```

### Using Soft Delete

```python
# Soft delete (default)
student.delete(request_user=request.user)

# Hard delete (permanent)
student.hard_delete()

# Restore deleted record
student.restore()

# Check if deleted
if student.is_deleted:
    print("This student has been deleted")

# Query only non-deleted records (default)
Student.objects.all()  # Excludes deleted

# Query all records including deleted
Student.all_objects.all()

# Query only deleted records
Student.all_objects.only_deleted()
```

### Logging User Actions

#### Automatic Logging (Recommended)

The middleware automatically logs all API requests. Just ensure it's added to `MIDDLEWARE` in settings:

```python
MIDDLEWARE = [
    # ... other middleware
    'django.contrib.auth.middleware.AuthenticationMiddleware',
    'core.middleware.RequestLoggingMiddleware',  # Add this
    # ... other middleware
]
```

#### Manual Logging in Views

```python
from core.utils.logging import log_user_action, log_create_action, log_update_action, log_delete_action
from audit.models import ActionLog

# In CreateView
def perform_create(self, serializer):
    instance = serializer.save(created_by=self.request.user)
    log_create_action(
        user=self.request.user,
        entity=instance,
        request=self.request
    )

# In UpdateView
def perform_update(self, serializer):
    old_instance = self.get_object()
    old_data = {
        'last_name': old_instance.last_name,
        'first_name': old_instance.first_name,
    }
    
    new_instance = serializer.save()
    new_data = {
        'last_name': new_instance.last_name,
        'first_name': new_instance.first_name,
    }
    
    log_update_action(
        user=self.request.user,
        entity=new_instance,
        request=self.request,
        old_data=old_data,
        new_data=new_data
    )

# In DestroyView
def perform_destroy(self, instance):
    entity_type = instance.__class__.__name__
    log_delete_action(
        user=self.request.user,
        entity_type=entity_type,
        entity_id=instance.id,
        entity_str=str(instance),
        request=self.request
    )
    
    instance.delete(request_user=self.request.user)
```

#### Logging Specific Actions

```python
from audit.models import ActionLog
from core.utils.logging import log_user_action

# Log enrollment status change
log_user_action(
    user=request.user,
    action=ActionLog.Action.STATUS_CHANGED,
    entity_type='Enrollment',
    entity_id=enrollment.id,
    payload={
        'old_status': old_status,
        'new_status': new_status,
        'reason': reason
    },
    request=request
)

# Log payment cancellation
log_user_action(
    user=request.user,
    action=ActionLog.Action.PAYMENT_CANCELLED,
    entity_type='Payment',
    entity_id=payment.id,
    payload={
        'reason': cancellation_note,
        'amount': payment.amount
    },
    request=request
)
```

### Querying Action Logs

```python
from audit.models import ActionLog
from django.utils import timezone
from datetime import timedelta

# Get all logs for a user
logs = ActionLog.objects.filter(user=user)

# Get logs for a specific entity
logs = ActionLog.objects.filter(
    entity_type='Student',
    entity_id=student_id
)

# Get logs from last 7 days
week_ago = timezone.now() - timedelta(days=7)
logs = ActionLog.objects.filter(created_at__gte=week_ago)

# Get all delete actions
logs = ActionLog.objects.filter(action__endswith='_DELETED')

# Get logs with IP address
logs = ActionLog.objects.filter(ip_address='192.168.1.1')

# Get logs for specific action type
logs = ActionLog.objects.filter(action=ActionLog.Action.INVOICE_CREATED)
```

## Updated Action Types

The system now tracks 40+ action types:

### Student Actions
- `STUDENT_CREATED`
- `STUDENT_UPDATED`
- `STUDENT_DELETED`

### Mentor Actions
- `MENTOR_CREATED`
- `MENTOR_UPDATED`
- `MENTOR_DELETED`

### Enrollment Actions
- `ENROLLMENT_CREATED`
- `ENROLLMENT_UPDATED`
- `ENROLLMENT_DELETED`
- `STATUS_CHANGED`
- `FREEZE_SET`
- `TRANSFER`
- `PRICE_CHANGED`

### Financial Actions
- `INVOICE_CREATED`
- `INVOICE_UPDATED`
- `INVOICE_DELETED`
- `INVOICE_CANCELLED`
- `PAYMENT_ACCEPTED`
- `PAYMENT_UPDATED`
- `PAYMENT_DELETED`
- `PAYMENT_CANCELLED`
- `PAYMENT_CANCEL_REQUESTED`
- `EXPENSE_CREATED`
- `EXPENSE_UPDATED`
- `EXPENSE_DELETED`
- `INCOME_CREATED`
- `INCOME_UPDATED`
- `INCOME_DELETED`

### Group & Schedule Actions
- `GROUP_CREATED`
- `GROUP_UPDATED`
- `GROUP_DELETED`
- `SCHEDULE_CREATED`
- `SCHEDULE_UPDATED`
- `SCHEDULE_DELETED`

### Catalog Actions
- `COURSE_CREATED`
- `COURSE_UPDATED`
- `COURSE_DELETED`
- `ROOM_CREATED`
- `ROOM_UPDATED`
- `ROOM_DELETED`

### Attendance Actions
- `ATTENDANCE_CREATED`
- `ATTENDANCE_UPDATED`
- `ATTENDANCE_DELETED`
- `MENTOR_CHECK_IN`
- `MENTOR_CHECK_OUT`
- `MENTOR_ATTENDANCE_CANCELLED`
- `MENTOR_ATTENDANCE_ARCHIVED`

### User Actions
- `USER_LOGIN`
- `USER_LOGOUT`
- `USER_CREATED`
- `USER_UPDATED`
- `USER_DELETED`

### System Actions
- `API_REQUEST` - Generic API request logging

## Migration Guide

### Step 1: Add Soft Delete Fields to Models

For each model you want to support soft delete:

```python
# Add to model
deleted_at = models.DateTimeField(null=True, blank=True)
deleted_by = models.ForeignKey(
    'accounts.User',
    on_delete=models.SET_NULL,
    null=True,
    blank=True,
    related_name='%(class)s_deleted_items'
)

# Add manager
objects = SoftDeleteManager()
all_objects = models.Manager()
```

### Step 2: Update Model's delete() Method

```python
def delete(self, using=None, keep_parents=False, request_user=None):
    from django.utils import timezone
    self.deleted_at = timezone.now()
    if request_user:
        self.deleted_by = request_user
    self.save(update_fields=['deleted_at', 'deleted_by', 'updated_at'])
```

### Step 3: Create Migration

```bash
python manage.py makemigrations
python manage.py migrate
```

### Step 4: Update Views to Pass request_user

```python
# In views
def perform_destroy(self, instance):
    instance.delete(request_user=self.request.user)
```

### Step 5: Add Logging to Views

Add manual logging or rely on automatic middleware logging.

## Best Practices

1. **Always use soft delete for business entities** - Students, mentors, enrollments, invoices, etc.
2. **Use hard delete only for temporary/cache data** - Logs, tokens, sessions
3. **Log all user-initiated actions** - Especially create, update, delete
4. **Include before/after data for updates** - Helps with debugging and audit
5. **Don't log sensitive data** - Passwords, tokens, personal info
6. **Regular cleanup of old logs** - Use management command (see below)
7. **Test both soft and hard delete paths** - Ensure data integrity

## Management Commands

### Cleanup Old Deleted Records

```bash
# Delete records older than 90 days
python manage.py cleanup_deleted_records --days 90

# Dry run (show what would be deleted)
python manage.py cleanup_deleted_records --days 90 --dry-run
```

### Export Audit Logs

```bash
# Export logs to JSON
python manage.py export_audit_logs --start-date 2024-01-01 --end-date 2024-12-31 --output audit_logs.json
```

## Database Considerations

### Indexes

The ActionLog model includes indexes on:
- `created_at` (for time-based queries)
- `entity_type` + `entity_id` (for entity-specific queries)
- `user` + `created_at` (for user activity queries)
- `action` (for action type queries)

### Performance

- Soft delete adds a `WHERE deleted_at IS NULL` to all queries
- Consider partitioning ActionLog table if it grows very large
- Archive old logs periodically

## Troubleshooting

### Issue: Queries returning deleted records

**Solution**: Make sure you're using `objects` manager, not `all_objects`:
```python
# Correct - excludes deleted
Student.objects.all()

# Incorrect - includes deleted
Student.all_objects.all()
```

### Issue: Foreign key constraints with soft delete

**Solution**: Use `on_delete=models.PROTECT` to prevent deletion of related records, or handle cascading manually.

### Issue: Logs not being created

**Solution**: 
1. Check middleware is in MIDDLEWARE list
2. Check user is authenticated
3. Check path starts with `/api/`
4. Check no exceptions in middleware

## API Endpoints for Audit Logs

```python
# Get all logs (admin only)
GET /api/audit/logs/

# Get logs for specific entity
GET /api/audit/logs/?entity_type=Student&entity_id=<uuid>

# Get logs for specific user
GET /api/audit/logs/?user_id=<uuid>

# Get logs by date range
GET /api/audit/logs/?date_from=2024-01-01&date_to=2024-12-31

# Get specific action types
GET /api/audit/logs/?action=invoice_created

# Get deleted items
GET /api/students/?include_deleted=true
```

## Security Considerations

1. **Audit logs are immutable** - Cannot be modified or deleted via API
2. **Only admins can view all logs** - Regular users see only their own actions
3. **IP addresses are logged** - For security auditing
4. **User agents are logged** - For device tracking
5. **Request bodies are logged** - Limited to 10KB to prevent abuse

## Future Enhancements

- [ ] Add real-time log streaming via WebSocket
- [ ] Add log analytics dashboard
- [ ] Add automated alerts for suspicious activities
- [ ] Add log compression/archiving
- [ ] Add GDPR compliance tools (right to be forgotten)
- [ ] Add two-person rule for critical deletions
