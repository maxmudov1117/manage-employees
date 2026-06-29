from django.db.models import Q
from django.utils import timezone
from drf_yasg import openapi
from drf_yasg.utils import swagger_auto_schema
from rest_framework.permissions import IsAuthenticated
from rest_framework.views import APIView

from apps.accounts.api import success
from apps.accounts.models import User
from apps.accounts.permissions import IsAdminOrManager
from apps.accounts.serializers import EmployeeListSerializer
from apps.attendance.models import DailyAttendance
from apps.tasks.models import TaskAssignment
from apps.tasks.serializers import TaskCardSerializer


class EmployeeDashboardView(APIView):
    """GET /api/employee/dashboard — hodimning balansi, faolligi va vazifalari."""

    permission_classes = [IsAuthenticated]

    @swagger_auto_schema(
        operation_summary="Hodim dashboardi",
        tags=["Dashboard"],
        responses={200: openapi.Response("Ma'lumot", examples={"application/json": {
            "status": "success",
            "data": {
                "balance": 8000.0, "daily_activity_percent": 100,
                "tasks": [{"id": 3, "title": "Test vazifa", "subtitle": "",
                           "report_time_type": "1 soatlik hisobot", "end_time": "15:00"}],
                "history": [{"title": "Vazifa bajarildi: Test vazifa", "amount": "+ 5000"}]}}})},
    )
    def get(self, request):
        user = request.user

        assignments = TaskAssignment.objects.filter(employee=user).select_related(
            "task"
        )
        total = assignments.count()
        completed = assignments.filter(
            status=TaskAssignment.Status.COMPLETED
        ).count()
        daily_activity = round(completed / total * 100) if total else 0

        pending_tasks = [
            a.task
            for a in assignments.filter(status=TaskAssignment.Status.PENDING)
        ]

        history = [
            {
                "title": t.title,
                "amount": f"+ {t.amount:g}" if t.amount >= 0 else f"{t.amount:g}",
            }
            for t in user.transactions.all()[:50]
        ]

        return success(
            {
                "balance": float(user.balance or 0),
                "daily_activity_percent": daily_activity,
                "tasks": TaskCardSerializer(pending_tasks, many=True).data,
                "history": history,
            }
        )


class AdminDashboardStatsView(APIView):
    """GET /api/admin/dashboard-stats — tashkilot bo'yicha umumiy statistika."""

    permission_classes = [IsAuthenticated, IsAdminOrManager]

    @swagger_auto_schema(
        operation_summary="Admin statistikasi",
        tags=["Dashboard"],
        responses={
            200: openapi.Response("Statistika", examples={"application/json": {
                "status": "success",
                "data": {
                    "attendance": {"present": 3, "absent": 4, "late": 3},
                    "departments_activity": {"Markaziy do'kon": 50}}}}),
            403: openapi.Response("Ruxsat yo'q", examples={"application/json": {
                "status": "error", "message": "Bu amal uchun ruxsatingiz yo'q."}}),
        },
    )
    def get(self, request):
        today = timezone.localdate()
        employees = User.objects.filter(role=User.Role.EMPLOYEE)
        total_employees = employees.count()

        # Bugungi kunlik jurnaldan holatlarni o'qiymiz (yagona manba)
        todays = DailyAttendance.objects.filter(date=today)
        present_user_ids = set(
            todays.exclude(status=DailyAttendance.Status.ABSENT).values_list(
                "employee_id", flat=True
            )
        )
        present = len(present_user_ids)
        late = todays.filter(status=DailyAttendance.Status.LATE).count()
        # Jurnalda yo'qlar ham kelmagan hisoblanadi
        absent = max(total_employees - present, 0)

        # Bo'limlar (filiallar) bo'yicha faollik: kelganlar foizi
        departments_activity = {}
        from apps.accounts.models import Branch

        for branch in Branch.objects.all():
            branch_emp_ids = set(
                employees.filter(branch=branch).values_list("id", flat=True)
            )
            if not branch_emp_ids:
                continue
            branch_present = len(branch_emp_ids & present_user_ids)
            percent = round(branch_present / len(branch_emp_ids) * 100)
            departments_activity[branch.name] = percent

        return success(
            {
                "attendance": {
                    "present": present,
                    "absent": absent,
                    "late": late,
                },
                "departments_activity": departments_activity,
            }
        )


class EmployeeListView(APIView):
    """GET /api/admin/employees?search=... — xodimlar ro'yxati va holati."""

    permission_classes = [IsAuthenticated, IsAdminOrManager]

    @swagger_auto_schema(
        operation_summary="Xodimlar ro'yxati",
        tags=["Dashboard"],
        manual_parameters=[
            openapi.Parameter(
                "search", openapi.IN_QUERY, type=openapi.TYPE_STRING,
                description="Ism/familiya/lavozim/telefon bo'yicha qidiruv",
            )
        ],
        responses={
            200: openapi.Response("Ro'yxat", examples={"application/json": {
                "status": "success",
                "data": [{"id": 9, "name": "Lazizbek Tojiboyev", "position": "Himoyachi",
                          "status": "online", "last_seen_time": "13:31",
                          "last_location": {"lat": 41.2995, "lng": 69.2401}}]}}),
            403: openapi.Response("Ruxsat yo'q", examples={"application/json": {
                "status": "error", "message": "Bu amal uchun ruxsatingiz yo'q."}}),
        },
    )
    def get(self, request):
        search = request.query_params.get("search", "").strip()
        qs = User.objects.filter(role=User.Role.EMPLOYEE)
        if search:
            qs = qs.filter(
                Q(first_name__icontains=search)
                | Q(last_name__icontains=search)
                | Q(username__icontains=search)
                | Q(position__icontains=search)
                | Q(phone__icontains=search)
            )
        qs = qs.order_by("first_name", "last_name")
        return success(EmployeeListSerializer(qs, many=True).data)
