from django.db import migrations


class Migration(migrations.Migration):

    dependencies = [
        ('attendance', '0007_lesson_reschedule_substitute'),
    ]

    operations = [
        migrations.RemoveField(
            model_name='lesson',
            name='topic',
        ),
    ]
