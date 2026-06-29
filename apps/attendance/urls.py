from django.urls import path

from .views import AttendanceSubmitView

urlpatterns = [
    path("attendance/submit", AttendanceSubmitView.as_view(), name="attendance-submit"),
]
