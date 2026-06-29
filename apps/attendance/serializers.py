from rest_framework import serializers

from .models import Attendance


class AttendanceSubmitSerializer(serializers.Serializer):
    """POST /api/attendance/submit (multipart/form-data)."""

    image = serializers.ImageField()
    latitude = serializers.FloatField()
    longitude = serializers.FloatField()
    accuracy = serializers.FloatField(required=False, allow_null=True)
    is_mock_location = serializers.BooleanField(required=False, default=False)
    device_id = serializers.CharField(required=False, allow_blank=True, default="")
    type = serializers.ChoiceField(choices=Attendance.Type.choices)
