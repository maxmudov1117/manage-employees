from django.urls import path

from .views import AdminDashboardStatsView, EmployeeDashboardView, EmployeeListView

urlpatterns = [
    path("employee/dashboard", EmployeeDashboardView.as_view(), name="employee-dashboard"),
    path("admin/dashboard-stats", AdminDashboardStatsView.as_view(), name="admin-stats"),
    path("admin/employees", EmployeeListView.as_view(), name="employees"),
]
