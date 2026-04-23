from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('attendance', '0006_add_lesson_and_refactor_attendance'),
    ]

    operations = [
        migrations.AddField(
            model_name='lesson',
            name='is_rescheduled',
            field=models.BooleanField(default=False, help_text='Урок перенесён'),
        ),
        migrations.AddField(
            model_name='lesson',
            name='rescheduled_from_date',
            field=models.DateTimeField(blank=True, null=True, help_text='Исходная дата до переноса'),
        ),
        migrations.AddField(
            model_name='lesson',
            name='substitute_mentor',
            field=models.ForeignKey(blank=True, help_text='Ментор-заменитель', null=True, on_delete=models.SET_NULL, related_name='substitute_lessons', to='people.mentor'),
        ),
        migrations.AddField(
            model_name='lesson',
            name='substitute_mentor_name',
            field=models.CharField(blank=True, help_text='Имя заменяющего (если не ментор из системы)', max_length=200),
        ),
    ]
