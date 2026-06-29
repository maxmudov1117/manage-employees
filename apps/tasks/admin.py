from django.contrib import admin

from .models import Task, TaskAssignment


class TaskAssignmentInline(admin.TabularInline):
    model = TaskAssignment
    extra = 0
    autocomplete_fields = ("employee",)
    readonly_fields = ("completed_at",)


@admin.register(Task)
class TaskAdmin(admin.ModelAdmin):
    list_display = ("title", "report_time_type", "deadline", "reward_amount", "created_by", "created_at")
    list_filter = ("created_at", "deadline")
    search_fields = ("title", "subtitle", "description")
    inlines = [TaskAssignmentInline]


@admin.register(TaskAssignment)
class TaskAssignmentAdmin(admin.ModelAdmin):
    list_display = ("task", "employee", "status", "completed_at")
    list_filter = ("status",)
    search_fields = ("task__title", "employee__username")
    autocomplete_fields = ("task", "employee")
