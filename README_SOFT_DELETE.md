# Soft Delete & Action Logging System

Complete implementation of soft deletion and comprehensive action logging for Django backend.

## 📁 Files Structure

```
core/
├── models.py                 # SoftDeleteModel, TimestampedModel
├── middleware.py             # RequestLoggingMiddleware
└── utils/
    └── logging.py            # Logging utility functions

audit/
├── models.py                 # Enhanced ActionLog with 40+ action types
└── signals.py                # Signal handlers for automatic logging

core/management/commands/
├── cleanup_deleted_records.py    # Cleanup old deleted records
└── export_audit_logs.py          # Export logs to JSON/CSV

Documentation/
├── QUICKSTART.md                 # Get started in 5 minutes
├── SOFT_DELETE_LOGGING_GUIDE.md  # Complete guide
├── EXAMPLES.md                   # Code examples
└── IMPLEMENTATION_SUMMARY.md     # Technical summary
```

## 🚀 Quick Start

```bash
# 1. Add middleware to settings.py
# 2. Run migrations
python manage.py makemigrations
python manage.py migrate

# 3. Update your models
# Change: class Student(models.Model)
# To:     class Student(SoftDeleteModel)

# 4. Update your views
# Add logging calls in perform_create/update/destroy
```

See **QUICKSTART.md** for detailed 5-minute guide.

## ✨ Features

### Soft Delete
- ✅ Mark records as deleted instead of removing
- ✅ Automatic filtering of deleted records
- ✅ Restore functionality
- ✅ Track who deleted what and when
- ✅ Hard delete option for permanent removal

### Action Logging
- ✅ Automatic API request logging (middleware)
- ✅ Manual logging for business actions
- ✅ 40+ predefined action types
- ✅ Before/after tracking for updates
- ✅ IP address and user agent capture
- ✅ Immutable audit trail

## 📊 What's Tracked

### Entity Actions
- Student, Mentor, Group, Course, Room
- Enrollment, Schedule, Attendance
- Invoice, Payment, Expense, Income

### Action Types
- Created, Updated, Deleted
- Status Changed, Freeze, Transfer
- Check In, Check Out
- Cancelled, Archived

### Metadata
- User who performed action
- Timestamp
- IP address
- User agent
- Request path and method
- Before/after data (for updates)

## 📖 Documentation

| Document | Purpose |
|----------|---------|
| **QUICKSTART.md** | Get started in 5 minutes |
| **SOFT_DELETE_LOGGING_GUIDE.md** | Complete implementation guide |
| **EXAMPLES.md** | Before/after code examples |
| **IMPLEMENTATION_SUMMARY.md** | Technical summary and reference |

## 🛠️ Usage Examples

### Soft Delete

```python
from core.models import SoftDeleteModel

class Student(SoftDeleteModel):
    last_name = models.CharField(max_length=100)
    # ... other fields

# Soft delete
student.delete(request_user=user)

# Restore
student.restore()

# Query (excludes deleted by default)
Student.objects.all()

# Query including deleted
Student.all_objects.all()
```

### Logging

```python
from core.utils.logging import log_create_action

# In your view
def perform_create(self, serializer):
    instance = serializer.save()
    log_create_action(
        user=self.request.user,
        entity=instance,
        request=self.request
    )
```

### Query Logs

```python
from audit.models import ActionLog

# Get all logs for a student
logs = ActionLog.objects.filter(
    entity_type='Student',
    entity_id=student_id
)

# Get all deletions
logs = ActionLog.objects.filter(
    action__endswith='_DELETED'
)
```

## 🔧 Management Commands

### Cleanup Deleted Records

```bash
# Delete records older than 90 days
python manage.py cleanup_deleted_records --days 90

# Preview what would be deleted
python manage.py cleanup_deleted_records --days 90 --dry-run
```

### Export Audit Logs

```bash
# Export to JSON
python manage.py export_audit_logs \
  --start-date 2024-01-01 \
  --end-date 2024-12-31 \
  --output audit_logs.json
```

## 📋 Checklist

Before deploying to production:

- [ ] Add middleware to `MIDDLEWARE` in settings.py
- [ ] Run migrations
- [ ] Update critical models (Student, Mentor, Invoice, Payment)
- [ ] Update views to use soft delete
- [ ] Add logging to create/update/delete operations
- [ ] Test soft delete and restore
- [ ] Test logging is working
- [ ] Set up automated cleanup job (cron)
- [ ] Update remaining models
- [ ] Add admin interface for viewing logs
- [ ] Review security and access control

## 🔒 Security Notes

- Audit logs are immutable (cannot be modified)
- Only admins should have full log access
- IP addresses are logged (GDPR consideration)
- Don't log sensitive data (passwords, tokens)
- Use `on_delete=models.PROTECT` for critical relationships

## 📈 Performance Tips

- ActionLog has indexes on commonly queried fields
- Soft delete adds `WHERE deleted_at IS NULL` to queries
- Archive old logs periodically
- Use `select_related` and `prefetch_related` for queries

## 🐛 Troubleshooting

| Issue | Solution |
|-------|----------|
| Deleted records showing up | Use `objects` not `all_objects` |
| Logs not created | Check middleware in settings |
| FK constraint errors | Use `on_delete=models.PROTECT` |
| Performance issues | Add indexes, archive old data |

## 📞 Support

1. Check documentation files
2. Review examples in `EXAMPLES.md`
3. Check Django logs for errors
4. Test in shell: `python manage.py shell`

## 🎯 Benefits

✅ **No Data Loss** - All deletions are reversible
✅ **Complete Audit** - Track every action
✅ **Compliance** - Meet regulatory requirements
✅ **Debugging** - Easy to trace issues
✅ **Security** - Detect suspicious activities
✅ **Analytics** - Understand user behavior

## 📝 License

Internal use only - IT Coursar

---

**Ready to start?** See [QUICKSTART.md](QUICKSTART.md)
