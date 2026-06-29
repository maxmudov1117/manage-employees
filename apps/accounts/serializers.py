from rest_framework import serializers

from .models import User


class LoginSerializer(serializers.Serializer):
    username = serializers.CharField()
    password = serializers.CharField(write_only=True, style={"input_type": "password"})


class ChangePasswordSerializer(serializers.Serializer):
    """Yangi parol o'rnatish. Eski parol so'ralmaydi."""

    new_password = serializers.CharField(write_only=True, min_length=1)
    user_id = serializers.IntegerField(
        required=False,
        help_text="Ixtiyoriy: admin/menejer boshqa hodim parolini tiklashi uchun.",
    )


class UserSerializer(serializers.ModelSerializer):
    """Login javobidagi user obyekti. branch_id FK ustuni avtomatik kiritiladi."""

    class Meta:
        model = User
        fields = [
            "id",
            "first_name",
            "last_name",
            "role",
            "position",
            "branch_id",
        ]


class EmployeeListSerializer(serializers.ModelSerializer):
    """Admin/Menejer uchun xodimlar ro'yxati."""

    name = serializers.SerializerMethodField()
    status = serializers.SerializerMethodField()
    last_seen_time = serializers.SerializerMethodField()
    last_location = serializers.SerializerMethodField()

    class Meta:
        model = User
        fields = [
            "id",
            "name",
            "position",
            "status",
            "last_seen_time",
            "last_location",
        ]

    def get_name(self, obj):
        return obj.get_full_name() or obj.username

    def get_status(self, obj):
        return "online" if obj.is_online else "offline"

    def get_last_seen_time(self, obj):
        if not obj.last_seen:
            return None
        from django.utils import timezone

        return timezone.localtime(obj.last_seen).strftime("%H:%M")

    def get_last_location(self, obj):
        if obj.last_latitude is None or obj.last_longitude is None:
            return None
        return {"lat": obj.last_latitude, "lng": obj.last_longitude}
