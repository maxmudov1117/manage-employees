from drf_yasg import openapi
from drf_yasg.utils import swagger_auto_schema
from rest_framework.permissions import IsAuthenticated
from rest_framework.views import APIView

from apps.accounts.api import success

from .models import Notification
from .serializers import NotificationSerializer


class NotificationListView(APIView):
    """GET /api/notifications — joriy foydalanuvchining bildirishnomalari."""

    permission_classes = [IsAuthenticated]

    @swagger_auto_schema(
        operation_summary="Bildirishnomalar ro'yxati",
        tags=["Bildirishnoma"],
        responses={200: openapi.Response("Ro'yxat", examples={"application/json": {
            "status": "success",
            "data": {
                "unread_count": 1,
                "items": [{"id": 1, "title": "Yangi vazifa: Test", "message": "tekshiruv",
                           "type": "task", "is_read": False,
                           "created_at": "2026-06-29T08:00:00Z"}]}}})},
    )
    def get(self, request):
        qs = Notification.objects.filter(user=request.user)
        data = NotificationSerializer(qs, many=True).data
        unread = qs.filter(is_read=False).count()
        return success({"unread_count": unread, "items": data})


class MarkNotificationReadView(APIView):
    """POST /api/notifications/<id>/read — bildirishnomani o'qilgan deb belgilash."""

    permission_classes = [IsAuthenticated]

    @swagger_auto_schema(
        operation_summary="Bildirishnomani o'qilgan deb belgilash",
        tags=["Bildirishnoma"],
        responses={200: openapi.Response("Belgilandi", examples={"application/json": {
            "status": "success", "message": "O'qilgan deb belgilandi", "data": {}}})},
    )
    def post(self, request, pk):
        Notification.objects.filter(pk=pk, user=request.user).update(is_read=True)
        return success(message="O'qilgan deb belgilandi")
