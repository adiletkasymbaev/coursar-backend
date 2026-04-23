# Migration Checklist

Use this checklist when updating your models and views to use soft delete and logging.

## Phase 1: Infrastructure Setup

- [ ] Add middleware to `config/settings.py`:
  ```python
  'core.middleware.RequestLoggingMiddleware',
  ```
- [ ] Run initial migrations:
  ```bash
  python manage.py makemigrations
  python manage.py migrate
  ```
- [ ] Verify ActionLog model has new fields:
  ```python
  from audit.models import ActionLog
  ActionLog.objects.create(...)  # Test it works
  ```

## Phase 2: Model Updates

### For Each Model (Student, Mentor, Group, etc.)

- [ ] Update model to inherit from `SoftDeleteModel`:
  ```python
  from core.models import SoftDeleteModel
  
  class MyModel(SoftDeleteModel):
      # Remove 'id' field - it's in parent class
      # Remove 'created_at' - it's in parent class
      # Keep your business fields
  ```

- [ ] OR add soft delete fields manually if can't inherit:
  ```python
  objects = SoftDeleteManager()
  all_objects = models.Manager()
  deleted_at = models.DateTimeField(null=True, blank=True)
  deleted_by = models.ForeignKey('accounts.User', ...)
  
  def delete(self, using=None, keep_parents=False, request_user=None):
      from django.utils import timezone
      self.deleted_at = timezone.now()
      if request_user:
          self.deleted_by = request_user
      self.save(update_fields=[...])
  ```

- [ ] Create and run migration:
  ```bash
  python manage.py makemigrations <app_name>
  python manage.py migrate
  ```

- [ ] Test soft delete:
  ```python
  obj = MyModel.objects.create(...)
  obj.delete(request_user=user)
  assert MyModel.objects.filter(id=obj.id).count() == 0
  assert MyModel.all_objects.filter(id=obj.id).count() == 1
  ```

## Phase 3: View Updates

### For Each CreateView

- [ ] Import logging utility:
  ```python
  from core.utils.logging import log_create_action
  ```

- [ ] Update `perform_create`:
  ```python
  def perform_create(self, serializer):
      instance = serializer.save(created_by=self.request.user)
      log_create_action(
          user=self.request.user,
          entity=instance,
          request=self.request
      )
  ```

### For Each UpdateView

- [ ] Import logging utility:
  ```python
  from core.utils.logging import log_update_action
  ```

- [ ] Update `perform_update`:
  ```python
  def perform_update(self, serializer):
      old_instance = self.get_object()
      old_data = {...}  # Capture old values
      
      new_instance = serializer.save()
      new_data = {...}  # Capture new values
      
      log_update_action(
          user=self.request.user,
          entity=new_instance,
          request=self.request,
          old_data=old_data,
          new_data=new_data
      )
  ```

### For Each DestroyView

- [ ] Import logging utility:
  ```python
  from core.utils.logging import log_delete_action
  ```

- [ ] Update `perform_destroy`:
  ```python
  def perform_destroy(self, instance):
      # Check constraints first
      if instance.related.exists():
          raise ValidationError(...)
      
      # Log it
      log_delete_action(
          user=self.request.user,
          entity_type=instance.__class__.__name__,
          entity_id=instance.id,
          request=self.request
      )
      
      # Soft delete
      instance.delete(request_user=self.request.user)
  ```

## Phase 4: Testing

### Test Soft Delete

- [ ] Create test object
- [ ] Delete it
- [ ] Verify it's not in `objects` queryset
- [ ] Verify it's in `all_objects` queryset
- [ ] Verify `deleted_at` is set
- [ ] Verify `is_deleted` property returns True
- [ ] Restore it
- [ ] Verify it's back in `objects` queryset

### Test Logging

- [ ] Create object via API
- [ ] Check ActionLog was created
- [ ] Update object via API
- [ ] Check ActionLog was created with old/new data
- [ ] Delete object via API
- [ ] Check ActionLog was created
- [ ] Verify IP address is logged
- [ ] Verify user agent is logged

### Test Queries

- [ ] Query non-deleted records (default)
- [ ] Query all records including deleted
- [ ] Query only deleted records
- [ ] Filter by deleted_at
- [ ] Filter by deleted_by

## Phase 5: Priority Models

Update these models first (in order):

1. [ ] **Student** - Critical entity
2. [ ] **Mentor** - Critical entity
3. [ ] **Group** - Critical entity
4. [ ] **Enrollment** - Critical relationship
5. [ ] **Invoice** - Financial data
6. [ ] **Payment** - Financial data
7. [ ] **Course** - Catalog
8. [ ] **Room** - Catalog
9. [ ] **Attendance** - Operational data
10. [ ] **Schedule** - Operational data
11. [ ] **Expense** - Financial data
12. [ ] **Income** - Financial data

## Phase 6: Admin Interface (Optional)

- [ ] Add admin view for ActionLog
- [ ] Add filter by date range
- [ ] Add filter by entity type
- [ ] Add filter by user
- [ ] Add filter by action type
- [ ] Add read-only permissions (no add/change/delete)

## Phase 7: Automation

- [ ] Set up cron job for cleanup:
  ```bash
  # Run daily at 2 AM
  0 2 * * * cd /path/to/backend && python manage.py cleanup_deleted_records --days 90
  ```

- [ ] Set up log export (weekly/monthly)
- [ ] Set up monitoring/alerting for errors

## Phase 8: Documentation

- [ ] Document soft delete behavior for team
- [ ] Update API documentation
- [ ] Create runbook for restoring deleted items
- [ ] Document query patterns (objects vs all_objects)

## Phase 9: Security Review

- [ ] Review who can access ActionLog
- [ ] Ensure logs are immutable
- [ ] Check GDPR compliance for IP logging
- [ ] Review data retention policies
- [ ] Set up access logging for admin actions

## Phase 10: Performance Optimization

- [ ] Add indexes to frequently queried fields
- [ ] Review query performance with EXPLAIN
- [ ] Set up query logging in dev
- [ ] Monitor slow queries in production
- [ ] Consider partitioning ActionLog table

## Verification Commands

### Check Migrations

```bash
python manage.py showmigrations
```

### Check Model Fields

```python
from people.models import Student
[f.name for f in Student._meta.fields]
# Should include: id, created_at, updated_at, deleted_at, deleted_by
```

### Check Managers

```python
from people.models import Student
Student.objects  # Should be SoftDeleteManager
Student.all_objects  # Should be regular Manager
```

### Check Logs

```python
from audit.models import ActionLog
ActionLog.objects.count()  # Should increase with actions
```

### Test Middleware

```bash
# Make an API request
curl -H "Authorization: Bearer <token>" http://localhost:8000/api/students/

# Check log was created
python manage.py shell
>>> from audit.models import ActionLog
>>> ActionLog.objects.filter(action=ActionLog.Action.API_REQUEST).count()
```

## Common Issues & Solutions

| Issue | Solution |
|-------|----------|
| Migration fails on id field | Remove id from model, it's in SoftDeleteModel |
| Deleted records appear in queries | Use `objects` not `all_objects` |
| Can't delete related objects | Use `on_delete=models.PROTECT` or handle cascade |
| Logs not created | Check middleware in MIDDLEWARE |
| Duplicate logs | Middleware + manual logging is OK, they serve different purposes |
| Performance slow | Add indexes, use select_related |

## Rollback Plan

If you need to rollback:

1. Stop deploying new code
2. Revert model changes (keep soft delete fields)
3. Update views to use hard delete again
4. Keep middleware for logging
5. Monitor for issues

## Success Criteria

✅ All critical models support soft delete
✅ All create/update/delete operations are logged
✅ Middleware is logging API requests
✅ Tests pass for soft delete and logging
✅ Team trained on new patterns
✅ Documentation complete
✅ Automation in place for cleanup

---

**Ready?** Start with Phase 1 and work through systematically! 🚀
