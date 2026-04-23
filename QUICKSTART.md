# Quick Start Guide

Get soft delete and logging working in 5 minutes!

## Step 1: Add Middleware (1 minute)

Edit `config/settings.py`:

```python
MIDDLEWARE = [
    # ... existing middleware ...
    'django.contrib.auth.middleware.AuthenticationMiddleware',
    'core.middleware.RequestLoggingMiddleware',  # ← Add this line
    # ... rest of middleware ...
]
```

## Step 2: Run Migrations (1 minute)

```bash
python manage.py makemigrations
python manage.py migrate
```

This creates:
- `deleted_at` and `deleted_by` fields on ActionLog
- IP address and user agent fields
- All necessary indexes

## Step 3: Update One Model (2 minutes)

Pick one model to test with (e.g., Student):

```python
# people/models.py
from core.models import SoftDeleteModel

class Student(SoftDeleteModel):  # Change this line
    # Remove id field - it's in SoftDeleteModel now
    last_name = models.CharField(max_length=100)
    first_name = models.CharField(max_length=100)
    # ... rest of fields
    created_by = models.ForeignKey(User, on_delete=models.PROTECT)
```

Run migration:
```bash
python manage.py makemigrations people
python manage.py migrate
```

## Step 4: Update One View (1 minute)

```python
# people/views.py
from core.utils.logging import log_delete_action

class StudentDeleteView(generics.DestroyAPIView):
    def perform_destroy(self, instance):
        # Log it
        log_delete_action(
            user=self.request.user,
            entity_type='Student',
            entity_id=instance.id,
            request=self.request
        )
        
        # Soft delete it
        instance.delete(request_user=self.request.user)
```

## Step 5: Test It! (1 minute)

```bash
# In Django shell
python manage.py shell

>>> from people.models import Student
>>> from audit.models import ActionLog

# Create a student
>>> s = Student.objects.create(
...     last_name='Test',
...     first_name='User',
...     created_by=User.objects.first()
... )

# Check it exists
>>> Student.objects.count()
1

# Delete it
>>> s.delete(request_user=User.objects.first())

# Check it's "gone" (soft deleted)
>>> Student.objects.count()
0

# Check it's actually there (with deleted)
>>> Student.all_objects.count()
1

# Check the log
>>> ActionLog.objects.filter(entity_type='Student').count()
2  # creation + deletion
```

## That's It! 🎉

You now have:
- ✅ Soft delete working
- ✅ Automatic API request logging
- ✅ Manual action logging
- ✅ Full audit trail

## What's Next?

### Update More Models

Repeat Step 3-4 for all your models:
- Student ✓
- Mentor
- Group
- Enrollment
- Invoice
- Payment
- Course
- Room
- Attendance
- Schedule
- Expense
- Income

### Query Deleted Items

```python
# Get deleted only
deleted = Student.all_objects.only_deleted()

# Restore
student = deleted.first()
student.restore()

# Check if deleted
if student.is_deleted:
    print("Was deleted")
```

### View Logs

```python
from audit.models import ActionLog
from django.utils import timezone
from datetime import timedelta

# Logs from last 24 hours
yesterday = timezone.now() - timedelta(days=1)
logs = ActionLog.objects.filter(created_at__gte=yesterday)

# Logs for specific user
logs = ActionLog.objects.filter(user=user)

# Logs for specific entity
logs = ActionLog.objects.filter(
    entity_type='Student',
    entity_id=student_id
)

# All deletions
logs = ActionLog.objects.filter(action__endswith='_DELETED')
```

### Cleanup Old Data

```bash
# Delete soft-deleted records older than 90 days
python manage.py cleanup_deleted_records --days 90

# Preview first
python manage.py cleanup_deleted_records --days 90 --dry-run
```

## Common Issues

### "Field 'id' doesn't exist"
You forgot to remove the `id` field from your model when inheriting from `SoftDeleteModel`.

### "Deleted records still showing up"
Make sure you're using `Student.objects.all()` not `Student.all_objects.all()`.

### "Logs not being created"
Check that middleware is in `MIDDLEWARE` list in settings.py.

### "Foreign key constraint error"
Use `on_delete=models.PROTECT` for related objects or handle cascading manually.

## Need Help?

- 📖 Full guide: `SOFT_DELETE_LOGGING_GUIDE.md`
- 💻 Examples: `EXAMPLES.md`
- 📊 Summary: `IMPLEMENTATION_SUMMARY.md`
