from rest_framework import serializers

from .models import Task, TaskAssignment


class TaskCardSerializer(serializers.ModelSerializer):
    """Hodim dashboardidagi vazifa kartochkasi."""

    end_time = serializers.SerializerMethodField()

    class Meta:
        model = Task
        fields = ["id", "title", "subtitle", "report_time_type", "end_time"]

    def get_end_time(self, obj):
        return obj.end_time.strftime("%H:%M") if obj.end_time else None


class SendTaskSerializer(serializers.Serializer):
    """POST /api/admin/send-task."""

    employee_ids = serializers.ListField(
        child=serializers.IntegerField(), required=False, default=list,
        help_text="Bo'sh bo'lsa — barcha hodimlarga",
    )
    title = serializers.CharField(max_length=255)
    description = serializers.CharField(required=False, allow_blank=True, default="")
    subtitle = serializers.CharField(
        required=False, allow_blank=True, default="", max_length=255
    )
    report_time_type = serializers.CharField(
        required=False, allow_blank=True, default="", max_length=100
    )
    deadline = serializers.DateTimeField(required=False, allow_null=True)
    reward_amount = serializers.DecimalField(
        max_digits=12, decimal_places=2, required=False, default=0
    )
