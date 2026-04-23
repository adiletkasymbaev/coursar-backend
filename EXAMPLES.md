# Examples: How to Update Your Code

This document provides concrete examples of how to update your existing code to use the new soft delete and logging system.

## Example 1: Updating a Model (Student)

### Before (Old Code)

```python
# people/models.py
import uuid
from django.db import models
from accounts.models import User

class Student(models.Model):
    id           = models.UUIDField(primary_key=True, default=uuid.uuid4)
    last_name    = models.CharField(max_length=100)
    first_name   = models.CharField(max_length=100)
    # ... other fields
    created_at   = models.DateTimeField(auto_now_add=True)
    created_by   = models.ForeignKey(User, on_delete=models.PROTECT)
    
    def __str__(self):
        return f"{self.last_name} {self.first_name}"
```

### After (New Code with Soft Delete)

```python
# people/models.py
import uuid
from django.db import models
from accounts.models import User
from core.models import SoftDeleteModel, SoftDeleteManager

class Student(SoftDeleteModel):  # Inherit from SoftDeleteModel
    # Remove id field - it's in SoftDeleteModel now
    last_name    = models.CharField(max_length=100)
    first_name   = models.CharField(max_length=100)
    # ... other fields
    # Remove created_at - it's in SoftDeleteModel now
    created_by   = models.ForeignKey(User, on_delete=models.PROTECT,
                                     related_name='created_students')
    
    # Optional: Add custom manager methods
    def get_financial_stats(self):
        # Your existing method
        pass
    
    def __str__(self):
        return f"{self.last_name} {self.first_name}"
```

### Migration

```bash
python manage.py makemigrations people
python manage.py migrate
```

The migration will add:
- `deleted_at` column
- `deleted_by` column
- `updated_at` column (if not exists)
- Change primary key if needed

---

## Example 2: Updating a View (StudentDeleteView)

### Before (Old Code)

```python
# people/views.py
from rest_framework import generics

class StudentDeleteView(generics.DestroyAPIView):
    """Удаление студента"""
    permission_classes = [IsAuthenticated]
    lookup_field = 'id'

    def get_queryset(self):
        return Student.objects.all()

    def perform_destroy(self, instance):
        if instance.enrollments.exists():
            from rest_framework.exceptions import ValidationError
            raise ValidationError({
                'detail': 'Нельзя удалить студента с активными зачислениями'
            })
        instance.delete()  # Hard delete!
```

### After (New Code with Soft Delete & Logging)

```python
# people/views.py
from rest_framework import generics
from core.utils.logging import log_delete_action

class StudentDeleteView(generics.DestroyAPIView):
    """Удаление студента (мягкое)"""
    permission_classes = [IsAuthenticated]
    lookup_field = 'id'

    def get_queryset(self):
        # By default, only returns non-deleted students
        return Student.objects.all()

    def perform_destroy(self, instance):
        if instance.enrollments.exists():
            from rest_framework.exceptions import ValidationError
            raise ValidationError({
                'detail': 'Нельзя удалить студента с активными зачислениями'
            })
        
        # Log the deletion
        log_delete_action(
            user=self.request.user,
            entity_type='Student',
            entity_id=instance.id,
            entity_str=str(instance),
            request=self.request
        )
        
        # Soft delete (pass request_user for audit)
        instance.delete(request_user=self.request.user)
```

---

## Example 3: Updating a Create View with Logging

### Before (Old Code)

```python
# people/views.py
class StudentCreateView(generics.CreateAPIView):
    """Создание студента"""
    serializer_class = StudentCreateSerializer
    permission_classes = [IsAuthenticated]

    def perform_create(self, serializer):
        serializer.save(created_by=self.request.user)
```

### After (New Code with Logging)

```python
# people/views.py
from core.utils.logging import log_create_action

class StudentCreateView(generics.CreateAPIView):
    """Создание студента"""
    serializer_class = StudentCreateSerializer
    permission_classes = [IsAuthenticated]

    def perform_create(self, serializer):
        instance = serializer.save(created_by=self.request.user)
        
        # Log the creation
        log_create_action(
            user=self.request.user,
            entity=instance,
            request=self.request,
            extra_data={
                'source': instance.source,
                'phone': instance.phone,
            }
        )
```

---

## Example 4: Updating an Update View with Before/After Logging

### Before (Old Code)

```python
# people/views.py
class StudentUpdateView(generics.UpdateAPIView):
    """Обновление студента"""
    serializer_class = StudentUpdateSerializer
    permission_classes = [IsAuthenticated]
    lookup_field = 'id'

    def get_queryset(self):
        return Student.objects.all()
```

### After (New Code with Logging)

```python
# people/views.py
from core.utils.logging import log_update_action

class StudentUpdateView(generics.UpdateAPIView):
    """Обновление студента"""
    serializer_class = StudentUpdateSerializer
    permission_classes = [IsAuthenticated]
    lookup_field = 'id'

    def get_queryset(self):
        return Student.objects.all()

    def perform_update(self, serializer):
        # Capture old data before update
        old_instance = self.get_object()
        old_data = {
            'last_name': old_instance.last_name,
            'first_name': old_instance.first_name,
            'middle_name': old_instance.middle_name,
            'phone': old_instance.phone,
            'parent_phone': old_instance.parent_phone,
            'birth_date': str(old_instance.birth_date) if old_instance.birth_date else None,
            'source': old_instance.source,
        }
        
        # Perform update
        new_instance = serializer.save()
        
        # Capture new data
        new_data = {
            'last_name': new_instance.last_name,
            'first_name': new_instance.first_name,
            'middle_name': new_instance.middle_name,
            'phone': new_instance.phone,
            'parent_phone': new_instance.parent_phone,
            'birth_date': str(new_instance.birth_date) if new_instance.birth_date else None,
            'source': new_instance.source,
        }
        
        # Log the update with before/after
        log_update_action(
            user=self.request.user,
            entity=new_instance,
            request=self.request,
            old_data=old_data,
            new_data=new_data
        )
```

---

## Example 5: Updating a Model with Manual Soft Delete (Mentor)

If you can't inherit from `SoftDeleteModel`, add fields manually:

### Before

```python
# people/models.py
class Mentor(models.Model):
    id               = models.UUIDField(primary_key=True, default=uuid.uuid4)
    full_name        = models.CharField(max_length=200)
    phone            = models.CharField(max_length=30)
    specializations  = models.JSONField(default=list)
    is_active        = models.BooleanField(default=True)
    
    def __str__(self):
        return self.full_name
```

### After

```python
# people/models.py
from django.utils import timezone
from core.models import SoftDeleteManager

class Mentor(models.Model):
    # Add managers
    objects = SoftDeleteManager()
    all_objects = models.Manager()
    
    id               = models.UUIDField(primary_key=True, default=uuid.uuid4)
    full_name        = models.CharField(max_length=200)
    phone            = models.CharField(max_length=30)
    specializations  = models.JSONField(default=list)
    is_active        = models.BooleanField(default=True)
    
    # Add soft delete fields
    deleted_at       = models.DateTimeField(null=True, blank=True)
    deleted_by       = models.ForeignKey(
        'accounts.User',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='mentors_deleted'
    )
    created_at       = models.DateTimeField(auto_now_add=True)
    updated_at       = models.DateTimeField(auto_now=True)
    
    def delete(self, using=None, keep_parents=False, request_user=None):
        """Мягкое удаление"""
        self.deleted_at = timezone.now()
        if request_user:
            self.deleted_by = request_user
        self.save(update_fields=['deleted_at', 'deleted_by', 'updated_at'])
    
    def hard_delete(self, *args, **kwargs):
        """Полное удаление"""
        super().delete(*args, **kwargs)
    
    def restore(self):
        """Восстановление"""
        self.deleted_at = None
        self.deleted_by = None
        self.save(update_fields=['deleted_at', 'deleted_by', 'updated_at'])
    
    @property
    def is_deleted(self):
        """Проверка на удаление"""
        return self.deleted_at is not None
    
    def __str__(self):
        return self.full_name
```

---

## Example 6: Querying with Soft Delete

```python
# Get only non-deleted students (default behavior)
students = Student.objects.all()

# Get all students including deleted
all_students = Student.all_objects.all()

# Get only deleted students
deleted_students = Student.all_objects.only_deleted()

# Check if a student is deleted
if student.is_deleted:
    print("This student has been deleted")

# Restore a deleted student
student.restore()

# Filter works normally (excludes deleted)
active_students = Student.objects.filter(source='instagram')

# To include deleted in filters
all_instagram_students = Student.all_objects.filter(source='instagram')
```

---

## Example 7: Handling Related Objects with Soft Delete

```python
# In Group model
class Group(SoftDeleteModel):
    # ... fields
    
    def delete(self, using=None, keep_parents=False, request_user=None):
        # Check for related objects before soft deleting
        if self.enrollments.exists():
            raise Exception("Cannot delete group with enrollments")
        
        # Call parent soft delete
        super().delete(using, keep_parents, request_user)

# In Enrollment model - handle soft-deleted groups
class Enrollment(SoftDeleteModel):
    group = models.ForeignKey(Group, on_delete=models.PROTECT)
    
    @property
    def group_name(self):
        if self.group.is_deleted:
            return f"{self.group.name} (удалена)"
        return self.group.name
```

---

## Example 8: Using Signals with Soft Delete

```python
# audit/signals.py
from django.db.models.signals import pre_delete
from django.dispatch import receiver
from people.models import Student

@receiver(pre_delete, sender=Student)
def log_student_deletion(sender, instance, **kwargs):
    """Log before student is soft deleted"""
    # Note: This fires for both soft and hard delete
    # For soft delete, better to log in the view
    pass
```

---

## Example 9: API Endpoint for Restoring Deleted Items

```python
# people/views.py
from rest_framework.views import APIView
from rest_framework.response import Response
from core.utils.logging import log_user_action
from audit.models import ActionLog

class StudentRestoreView(APIView):
    """Восстановление удалённого студента"""
    permission_classes = [IsAuthenticated]
    
    def post(self, request, id):
        # Use all_objects to get deleted student
        try:
            student = Student.all_objects.get(id=id, deleted_at__isnull=False)
        except Student.DoesNotExist:
            return Response(
                {'detail': 'Студент не найден или не был удалён'},
                status=404
            )
        
        # Restore
        student.restore()
        
        # Log the restoration
        log_user_action(
            user=request.user,
            action=ActionLog.Action.STUDENT_UPDATED,  # or create custom action
            entity_type='Student',
            entity_id=student.id,
            payload={
                'action': 'restored',
                'previous_deleted_at': str(student.deleted_at),
            },
            request=request
        )
        
        return Response({'detail': 'Студент восстановлен'})
```

---

## Example 10: Checking Permissions for Deleted Items

```python
# people/views.py
class StudentDetailView(generics.RetrieveAPIView):
    """Детальная информация о студенте"""
    serializer_class = StudentDetailSerializer
    permission_classes = [IsAuthenticated]
    lookup_field = 'id'

    def get_queryset(self):
        # By default, exclude deleted
        return Student.objects.all()
    
    def retrieve(self, request, *args, **kwargs):
        try:
            instance = self.get_object()
        except Student.DoesNotExist:
            # Check if it's a deleted student
            try:
                instance = Student.all_objects.get(id=kwargs['id'])
                if instance.is_deleted:
                    return Response(
                        {'detail': 'Студент был удалён'},
                        status=404
                    )
            except Student.DoesNotExist:
                pass
            raise
        
        serializer = self.get_serializer(instance)
        return Response(serializer.data)
```

---

## Quick Reference: What to Change

### Models
- [ ] Inherit from `SoftDeleteModel` OR add soft delete fields manually
- [ ] Add `SoftDeleteManager` as `objects`
- [ ] Add `all_objects = models.Manager()`
- [ ] Override `delete()` method
- [ ] Add `hard_delete()` method
- [ ] Add `restore()` method
- [ ] Add `is_deleted` property
- [ ] Update `related_name` for foreign keys if needed

### Views
- [ ] Import logging utilities
- [ ] Update `perform_create()` to log
- [ ] Update `perform_update()` to log with before/after
- [ ] Update `perform_destroy()` to log and soft delete
- [ ] Pass `request_user` to `delete()`

### Settings
- [ ] Add middleware to `MIDDLEWARE`:
  ```python
  'core.middleware.RequestLoggingMiddleware',
  ```

### Tests
- [ ] Update tests to handle soft delete
- [ ] Test restoration
- [ ] Test logging
- [ ] Test queries exclude deleted by default

---

## Common Pitfalls

1. **Forgetting to use `all_objects` when you need deleted records**
   - Solution: Always use `objects` for normal queries, `all_objects` when you need deleted

2. **Not passing `request_user` to `delete()`**
   - Solution: Always pass `request_user=self.request.user` in views

3. **Foreign key constraints**
   - Solution: Use `on_delete=models.PROTECT` or handle cascading manually

4. **Duplicate logging (middleware + manual)**
   - Solution: Middleware logs API requests, manual logging adds business context - both are OK

5. **Forgetting to run migrations**
   - Solution: Always run `makemigrations` and `migrate` after model changes
