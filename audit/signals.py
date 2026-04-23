from django.db.models.signals import post_save, pre_save, post_delete
from django.dispatch import receiver
from django.utils.timezone import now

from audit.models import ActionLog
from finance.models import Invoice, Payment, Expense, Income
from groups.models import Enrollment, Group, Schedule
from catalog.models import Course, Room
from people.models import Student, Mentor
from attendance.models import Attendance, MentorAttendance


@receiver(post_save, sender=Invoice)
def log_invoice_created(sender, instance, created, **kwargs):
    """Логирование создания счёта"""
    if created:
        ActionLog.objects.create(
            user=instance.created_by,
            action=ActionLog.Action.INVOICE_CREATED,
            entity_type='Invoice',
            entity_id=instance.id,
            payload={
                'student_id': str(instance.student.id),
                'amount': instance.amount,
                'period_start': str(instance.period_start),
                'period_end': str(instance.period_end),
                'due_date': str(instance.due_date)
            }
        )


@receiver(post_save, sender=Invoice)
def log_invoice_cancelled(sender, instance, **kwargs):
    """Логирование отмены счёта"""
    if instance.is_cancelled and instance.cancelled_by:
        # Проверяем, не было ли уже лога
        if not ActionLog.objects.filter(
            action=ActionLog.Action.INVOICE_CANCELLED,
            entity_type='Invoice',
            entity_id=instance.id
        ).exists():
            ActionLog.objects.create(
                user=instance.cancelled_by,
                action=ActionLog.Action.INVOICE_CANCELLED,
                entity_type='Invoice',
                entity_id=instance.id,
                payload={
                    'cancellation_note': instance.cancellation_note,
                    'cancelled_at': str(instance.cancelled_at)
                }
            )


@receiver(post_save, sender=Payment)
def log_payment_accepted(sender, instance, created, **kwargs):
    """Логирование приёма платежа"""
    if created:
        ActionLog.objects.create(
            user=instance.accepted_by,
            action=ActionLog.Action.PAYMENT_ACCEPTED,
            entity_type='Payment',
            entity_id=instance.id,
            payload={
                'invoice_id': str(instance.invoice.id),
                'student_id': str(instance.student.id),
                'amount': instance.amount,
                'paid_at': str(instance.paid_at)
            }
        )


@receiver(post_save, sender=Enrollment)
def log_enrollment_created(sender, instance, created, **kwargs):
    """Логирование создания зачисления"""
    if created:
        ActionLog.objects.create(
            user=instance.created_by,
            action=ActionLog.Action.ENROLLMENT_CREATED,
            entity_type='Enrollment',
            entity_id=instance.id,
            payload={
                'student_id': str(instance.student.id),
                'group_id': str(instance.group.id),
                'custom_price': instance.custom_price,
                'effective_price': instance.effective_price,
            }
        )


@receiver(post_save, sender=Enrollment)
def log_enrollment_status_changed(sender, instance, **kwargs):
    """Логирование изменения статуса зачисления"""
    if not instance._state.adding:  # Не новый объект
        # Проверяем, изменился ли статус
        try:
            old_instance = Enrollment.objects.get(pk=instance.pk)
            if old_instance.status != instance.status:
                ActionLog.objects.create(
                    user=instance.created_by,  # Или текущий пользователь из request
                    action=ActionLog.Action.STATUS_CHANGED,
                    entity_type='Enrollment',
                    entity_id=instance.id,
                    payload={
                        'old_status': old_instance.status,
                        'new_status': instance.status,
                        'exit_reason': instance.exit_reason if hasattr(instance, 'exit_reason') else None
                    }
                )
        except Enrollment.DoesNotExist:
            pass


@receiver(post_save, sender=Enrollment)
def log_enrollment_freeze(sender, instance, **kwargs):
    """Логирование заморозки зачисления"""
    if not instance._state.adding and instance.freeze_until:
        try:
            old_instance = Enrollment.objects.get(pk=instance.pk)
            if old_instance.freeze_until != instance.freeze_until and instance.freeze_until is not None:
                if instance.status == Enrollment.Status.FROZEN:
                    ActionLog.objects.create(
                        user=instance.created_by,
                        action=ActionLog.Action.FREEZE_SET,
                        entity_type='Enrollment',
                        entity_id=instance.id,
                        payload={
                            'freeze_until': str(instance.freeze_until),
                            'old_status': old_instance.status,
                            'new_status': instance.status
                        }
                    )
        except Enrollment.DoesNotExist:
            pass


@receiver(post_save, sender=Enrollment)
def log_enrollment_transfer(sender, instance, **kwargs):
    """Логирование перевода в другую группу"""
    if not instance._state.adding:
        try:
            old_instance = Enrollment.objects.get(pk=instance.pk)
            if old_instance.status != instance.status and instance.status == Enrollment.Status.TRANSFERRED:
                ActionLog.objects.create(
                    user=instance.created_by,
                    action=ActionLog.Action.TRANSFER,
                    entity_type='Enrollment',
                    entity_id=instance.id,
                    payload={
                        'transferred_to': str(instance.transferred_to.id) if instance.transferred_to else None,
                        'old_group_id': str(old_instance.group.id),
                        'new_group_id': str(instance.group.id) if instance.transferred_to else None
                    }
                )
        except Enrollment.DoesNotExist:
            pass


@receiver(post_save, sender=Group)
def log_group_price_changed(sender, instance, **kwargs):
    """Логирование изменения цены группы"""
    if not instance._state.adding:
        try:
            old_instance = Group.objects.get(pk=instance.pk)
            if old_instance.default_price != instance.default_price:
                ActionLog.objects.create(
                    user=None,  # Изменение через API/admin, user логируется в views
                    action=ActionLog.Action.PRICE_CHANGED,
                    entity_type='Group',
                    entity_id=instance.id,
                    payload={
                        'old_default_price': old_instance.default_price,
                        'new_default_price': instance.default_price,
                        'group_name': instance.name,
                        'course_id': str(instance.course.id),
                    }
                )
        except Group.DoesNotExist:
            pass


@receiver(post_save, sender=Course)
def log_course_price_changed(sender, instance, created, **kwargs):
    """Логирование изменения цены курса"""
    if not created:
        try:
            old_instance = Course.objects.get(pk=instance.pk)
            if old_instance.default_price != instance.default_price:
                ActionLog.objects.create(
                    user=None,  # Логируется в views/admin
                    action=ActionLog.Action.PRICE_CHANGED,
                    entity_type='Course',
                    entity_id=instance.id,
                    payload={
                        'old_default_price': old_instance.default_price,
                        'new_default_price': instance.default_price,
                        'course_name': instance.name,
                    }
                )
        except Course.DoesNotExist:
            pass


# ==================== ADDITIONAL SIGNALS ====================

@receiver(post_save, sender=Student)
def log_student_created(sender, instance, created, **kwargs):
    """Логирование создания студента"""
    if created:
        ActionLog.objects.create(
            user=instance.created_by,
            action=ActionLog.Action.STUDENT_CREATED,
            entity_type='Student',
            entity_id=instance.id,
            payload={
                'full_name': f'{instance.last_name} {instance.first_name}',
                'phone': instance.phone,
                'source': instance.source,
            }
        )


@receiver(post_save, sender=Mentor)
def log_mentor_created(sender, instance, created, **kwargs):
    """Логирование создания ментора"""
    if created:
        ActionLog.objects.create(
            user=None,  # Создаётся через API, user логируется там
            action=ActionLog.Action.MENTOR_CREATED,
            entity_type='Mentor',
            entity_id=instance.id,
            payload={
                'full_name': instance.full_name,
                'phone': instance.phone,
                'specializations': instance.specializations,
            }
        )


@receiver(post_save, sender=Group)
def log_group_created(sender, instance, created, **kwargs):
    """Логирование создания группы"""
    if created:
        ActionLog.objects.create(
            user=None,  # Логируется в views
            action=ActionLog.Action.GROUP_CREATED,
            entity_type='Group',
            entity_id=instance.id,
            payload={
                'name': instance.name,
                'course_id': str(instance.course.id),
                'mentor_id': str(instance.mentor.id),
                'status': instance.status,
            }
        )


@receiver(post_save, sender=Schedule)
def log_schedule_created(sender, instance, created, **kwargs):
    """Логирование создания расписания"""
    if created:
        ActionLog.objects.create(
            user=None,  # Логируется в views
            action=ActionLog.Action.SCHEDULE_CREATED,
            entity_type='Schedule',
            entity_id=instance.id,
            payload={
                'group_id': str(instance.group.id),
                'day_of_week': instance.day_of_week,
                'start_time': str(instance.start_time),
                'end_time': str(instance.end_time),
            }
        )


@receiver(post_save, sender=Attendance)
def log_attendance_created(sender, instance, created, **kwargs):
    """Логирование записи посещаемости"""
    if created:
        ActionLog.objects.create(
            user=instance.marked_by,
            action=ActionLog.Action.ATTENDANCE_CREATED,
            entity_type='Attendance',
            entity_id=instance.id,
            payload={
                'student_id': str(instance.student.id),
                'group_id': str(instance.group.id),
                'lesson_date': str(instance.lesson_date),
                'status': instance.status,
            }
        )


@receiver(post_save, sender=MentorAttendance)
def log_mentor_check_in_out(sender, instance, **kwargs):
    """Логирование прихода/ухода ментора"""
    if not instance._state.adding:
        try:
            old_instance = MentorAttendance.objects.get(pk=instance.pk)
            
            # Логирование прихода
            if old_instance.check_in is None and instance.check_in is not None:
                ActionLog.objects.create(
                    user=None,  # Автоматическое действие через QR
                    action=ActionLog.Action.MENTOR_CHECK_IN,
                    entity_type='MentorAttendance',
                    entity_id=instance.id,
                    payload={
                        'mentor_id': str(instance.mentor.id),
                        'mentor_name': instance.mentor.full_name,
                        'check_in': str(instance.check_in),
                        'device_model': instance.device_model,
                    }
                )
            
            # Логирование ухода
            if old_instance.check_out is None and instance.check_out is not None:
                ActionLog.objects.create(
                    user=None,
                    action=ActionLog.Action.MENTOR_CHECK_OUT,
                    entity_type='MentorAttendance',
                    entity_id=instance.id,
                    payload={
                        'mentor_id': str(instance.mentor.id),
                        'mentor_name': instance.mentor.full_name,
                        'check_out': str(instance.check_out),
                        'work_duration_minutes': instance.work_duration_minutes,
                    }
                )
        except MentorAttendance.DoesNotExist:
            pass


@receiver(post_save, sender=Expense)
def log_expense_created(sender, instance, created, **kwargs):
    """Логирование создания расхода"""
    if created:
        ActionLog.objects.create(
            user=instance.created_by,
            action=ActionLog.Action.EXPENSE_CREATED,
            entity_type='Expense',
            entity_id=instance.id,
            payload={
                'category': instance.category,
                'amount': instance.amount,
                'expense_date': str(instance.expense_date),
            }
        )


@receiver(post_save, sender=Income)
def log_income_created(sender, instance, created, **kwargs):
    """Логирование создания дохода"""
    if created:
        ActionLog.objects.create(
            user=instance.created_by,
            action=ActionLog.Action.INCOME_CREATED,
            entity_type='Income',
            entity_id=instance.id,
            payload={
                'type': instance.type,
                'amount': instance.amount,
                'income_date': str(instance.income_date),
            }
        )
