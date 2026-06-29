from django.urls import path

from .views import CompleteTaskView, SendTaskView

urlpatterns = [
    path("admin/send-task", SendTaskView.as_view(), name="send-task"),
    path("tasks/<int:task_id>/complete", CompleteTaskView.as_view(), name="complete-task"),
]
