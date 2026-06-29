from django.utils import timezone
from drf_yasg import openapi
from drf_yasg.utils import swagger_auto_schema
from rest_framework.permissions import IsAuthenticated
from rest_framework.views import APIView

from apps.accounts.api import error, success
from apps.accounts.models import User
from apps.accounts.permissions import IsAdminOrManager
from apps.notifications.models import Notification

from .models import Task, TaskAssignment
from .serializers import SendTaskSerializer


class SendTaskView(APIView):
    """POST /api/admin/send-task — Admin/Menejer xodim(lar)ga vazifa yuboradi."""

    permission_classes = [IsAuthenticated, IsAdminOrManager]

    @swagger_auto_schema(
        request_body=SendTaskSerializer,
        operation_summary="Xodim(lar)ga vazifa yuborish",
        tags=["Vazifalar"],
        responses={
            201: openapi.Response("Vazifa yuborildi", examples={"application/json": {
                "status": "success", "message": "Vazifa 2 ta hodimga yuborildi",
                "data": {"task_id": 3, "assigned_count": 2}}}),
            400: openapi.Response("Hodim topilmadi", examples={"application/json": {
                "status": "error", "message": "Vazifa yuborish uchun hodim topilmadi"}}),
            403: openapi.Response("Ruxsat yo'q", examples={"application/json": {
                "status": "error", "message": "Bu amal uchun ruxsatingiz yo'q."}}),
        },
    )
    def post(self, request):
        serializer = SendTaskSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data

        task = Task.objects.create(
            title=data["title"],
            subtitle=data.get("subtitle", ""),
            description=data.get("description", ""),
            report_time_type=data.get("report_time_type", ""),
            deadline=data.get("deadline"),
            reward_amount=data.get("reward_amount", 0),
            created_by=request.user,
        )

        employee_ids = data.get("employee_ids") or []
        if employee_ids:
            employees = User.objects.filter(
                id__in=employee_ids, role=User.Role.EMPLOYEE
            )
        else:
            # bo'sh bo'lsa — barcha oddiy hodimlarga
            employees = User.objects.filter(role=User.Role.EMPLOYEE)

        if not employees.exists():
            task.delete()
            return error("Vazifa yuborish uchun hodim topilmadi", status=400)

        assignments = []
        notifications = []
        for emp in employees:
            assignments.append(TaskAssignment(task=task, employee=emp))
            notifications.append(
                Notification(
                    user=emp,
                    title=f"Yangi vazifa: {task.title}",
                    message=task.description,
                    type=Notification.Type.TASK,
                )
            )
        TaskAssignment.objects.bulk_create(assignments)
        Notification.objects.bulk_create(notifications)

        return success(
            {
                "task_id": task.id,
                "assigned_count": len(assignments),
            },
            message=f"Vazifa {len(assignments)} ta hodimga yuborildi",
            status=201,
        )


class CompleteTaskView(APIView):
    """POST /api/tasks/<id>/complete — Hodim vazifani bajardim deb belgilaydi."""

    permission_classes = [IsAuthenticated]

    @swagger_auto_schema(
        operation_summary="Vazifani bajardim deb belgilash",
        tags=["Vazifalar"],
        responses={
            200: openapi.Response("Bajarildi", examples={"application/json": {
                "status": "success",
                "message": "Vazifa bajarildi! Balansingizga +5000 so'm qo'shildi.",
                "data": {"reward": 5000.0, "balance": 8000.0}}}),
            404: openapi.Response("Topilmadi", examples={"application/json": {
                "status": "error", "message": "Vazifa topilmadi"}}),
            400: openapi.Response("Takror", examples={"application/json": {
                "status": "error", "message": "Vazifa allaqachon bajarilgan"}}),
        },
    )
    def post(self, request, task_id):
        assignment = TaskAssignment.objects.filter(
            task_id=task_id, employee=request.user
        ).first()
        if assignment is None:
            return error("Vazifa topilmadi", status=404)
        if assignment.status == TaskAssignment.Status.COMPLETED:
            return error("Vazifa allaqachon bajarilgan", status=400)

        assignment.status = TaskAssignment.Status.COMPLETED
        assignment.completed_at = timezone.now()
        assignment.save(update_fields=["status", "completed_at"])

        # Mukofotni balansga qo'shamiz
        reward = assignment.task.reward_amount
        new_balance = request.user.balance or 0
        if reward and reward > 0:
            from apps.accounts.models import BalanceTransaction

            user = request.user
            user.balance = (user.balance or 0) + reward
            user.save(update_fields=["balance"])
            new_balance = user.balance
            BalanceTransaction.objects.create(
                user=user,
                title=f"Vazifa bajarildi: {assignment.task.title}",
                amount=reward,
            )
            message = f"Vazifa bajarildi! Balansingizga +{float(reward):g} so'm qo'shildi."
        else:
            message = "Vazifa bajarildi deb belgilandi."

        return success(
            {"reward": float(reward or 0), "balance": float(new_balance)},
            message=message,
        )
