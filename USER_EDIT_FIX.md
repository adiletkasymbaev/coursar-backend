# User Edit Fix

## Problem
The user edit button wasn't working when trying to update a user.

## Root Cause
The backend validation in `accounts/serializers.py` was checking if username/email already exists, but it didn't exclude the current user being edited. So when you tried to update a user without changing their username/email, the validation would fail with "a user with this name/email already exists" - even though it was the same user!

## Solution
Fixed the `validate_username()` and `validate_email()` methods in `UserCreateUpdateSerializer` to:
- **During Update**: Exclude the current user (`self.instance`) from the uniqueness check
- **During Create**: Check for existence as before

### Changed File
**`accounts/serializers.py`** (lines 73-91)

```python
def validate_username(self, value):
    """Проверка уникальности username"""
    # При обновлении исключаем текущего пользователя
    if self.instance:
        if User.objects.exclude(pk=self.instance.pk).filter(username=value).exists():
            raise serializers.ValidationError("Пользователь с таким именем уже существует")
    else:
        # При создании проверяем на существование
        if User.objects.filter(username=value).exists():
            raise serializers.ValidationError("Пользователь с таким именем уже существует")
    return value

def validate_email(self, value):
    """Проверка уникальности email"""
    # При обновлении исключаем текущего пользователя
    if self.instance:
        if User.objects.exclude(pk=self.instance.pk).filter(email=value).exists():
            raise serializers.ValidationError("Пользователь с таким email уже существует")
    else:
        # При создании проверяем на существование
        if User.objects.filter(email=value).exists():
            raise serializers.ValidationError("Пользователь с таким email уже существует")
    return value
```

## Frontend Behavior
The frontend is correctly:
1. Disabling the username field during edit (users can't change username)
2. Sending only `first_name`, `last_name`, `role`, and `is_active` when updating
3. Using PUT method for updates (which Django REST Framework handles correctly)

## Testing
You can now:
- ✅ Edit a user's first name, last name, role, and status
- ✅ Save changes successfully
- ✅ Get proper validation errors if trying to use another user's username/email
- ✅ Create new users with unique username/email

## No Frontend Changes Needed
The frontend code was already correct. Only the backend validation needed to be fixed.
