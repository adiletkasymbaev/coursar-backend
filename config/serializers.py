from rest_framework import serializers
from config.models import Configuration


class ConfigurationSerializer(serializers.ModelSerializer):
    grading_system_display = serializers.CharField(source='get_grading_system_display', read_only=True)

    class Meta:
        model = Configuration
        fields = [
            'id', 'grading_system', 'grading_system_display',
            'school_mode', 'attendance_edit_hours',
            'created_at', 'updated_at'
        ]
        read_only_fields = ['id', 'created_at', 'updated_at']


class ConfigurationUpdateSerializer(serializers.ModelSerializer):
    class Meta:
        model = Configuration
        fields = ['grading_system', 'school_mode', 'attendance_edit_hours']

    def validate_grading_system(self, value):
        old_config = Configuration.get_config()
        old_system = old_config.grading_system
        new_system = value

        if old_system != new_system:
            from attendance.models import Attendance
            graded_count = Attendance.objects.filter(grade__isnull=False).count()
            if graded_count > 0 and old_system != 'no_grades' and new_system != 'no_grades':
                pass

        return value

    def save(self, **kwargs):
        instance = Configuration.get_config()
        old_grading = instance.grading_system
        new_grading = self.validated_data.get('grading_system', old_grading)

        instance = super().save(**kwargs)

        if old_grading != new_grading:
            self._convert_grades(old_grading, new_grading)

        return instance

    def _convert_grades(self, old_system, new_system):
        from attendance.models import Attendance

        if old_system == new_system:
            return

        graded = Attendance.objects.filter(grade__isnull=False)

        if old_system == 'five_point' and new_system == 'hundred_point':
            for att in graded:
                att.grade = att.grade * 20
                att.save(update_fields=['grade'])

        elif old_system == 'hundred_point' and new_system == 'five_point':
            for att in graded:
                att.grade = round(att.grade / 20, 2)
                att.save(update_fields=['grade'])

        elif new_system == 'no_grades':
            graded.update(grade=None)

        elif old_system == 'no_grades':
            pass


class SchoolModeLabelsSerializer(serializers.Serializer):
    school_mode = serializers.BooleanField()
    labels = serializers.DictField()

    def get_labels(self):
        config = Configuration.get_config()
        if config.school_mode:
            return {
                'mentor': 'Учитель',
                'student': 'Ученик',
                'course': 'Предмет',
                'group': 'Класс',
                'mentors': 'Учителя',
                'students': 'Ученики',
                'courses': 'Предметы',
                'groups': 'Классы',
            }
        return {
            'mentor': 'Ментор',
            'student': 'Студент',
            'course': 'Курс',
            'group': 'Группа',
            'mentors': 'Менторы',
            'students': 'Студенты',
            'courses': 'Курсы',
            'groups': 'Группы',
        }