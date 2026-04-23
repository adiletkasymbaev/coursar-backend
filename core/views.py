from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
from django.conf import settings


class ConfigView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        return Response({
            'grading_system': getattr(settings, 'GRADING_SYSTEM', 'no_grades'),
            'school_mode': getattr(settings, 'SCHOOL_MODE', False),
            'attendance_edit_hours': getattr(settings, 'ATTENDANCE_EDIT_HOURS', 24),
        })
