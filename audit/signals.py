from django.db.models.signals import post_save
from django.dispatch import receiver
from django.utils.timezone import now

from audit.models import ActionLog
from finance.models import Invoice, Payment
from groups.models import Enrollment, Group
from catalog.models import Course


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
