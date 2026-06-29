from django.conf import settings
from django.db import models


class Task(models.Model):
    """Admin/Menejer tomonidan yuboriladigan vazifa."""

    title = models.CharField("Sarlavha", max_length=255)
    subtitle = models.CharField("Qo'shimcha sarlavha", max_length=255, blank=True)
    description = models.TextField("Tavsif", blank=True)
    report_time_type = models.CharField(
        "Hisobot turi", max_length=100, blank=True,
        help_text="Masalan: '1 soatlik hisobot'",
    )
    end_time = models.TimeField("Tugash vaqti", null=True, blank=True)
    deadline = models.DateTimeField("Muddat (deadline)", null=True, blank=True)
    reward_amount = models.DecimalField(
        "Mukofot summasi", max_digits=12, decimal_places=2, default=0
    )

    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        verbose_name="Yuboruvchi",
        on_delete=models.SET_NULL,
        null=True,
        related_name="created_tasks",
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = "Vazifa"
        verbose_name_plural = "Vazifalar"
        ordering = ["-created_at"]

    def __str__(self):
        return self.title


class TaskAssignment(models.Model):
    """Vazifaning bitta xodimga biriktirilishi va bajarilish holati."""

    class Status(models.TextChoices):
        PENDING = "pending", "Bajarilmoqda"
        COMPLETED = "completed", "Bajarildi"
        CANCELLED = "cancelled", "Bekor qilindi"

    task = models.ForeignKey(
        Task,
        verbose_name="Vazifa",
        on_delete=models.CASCADE,
        related_name="assignments",
    )
    employee = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        verbose_name="Hodim",
        on_delete=models.CASCADE,
        related_name="task_assignments",
    )
    status = models.CharField(
        "Holat", max_length=20, choices=Status.choices, default=Status.PENDING
    )
    completed_at = models.DateTimeField("Bajarilgan vaqt", null=True, blank=True)

    class Meta:
        verbose_name = "Vazifa biriktiruvi"
        verbose_name_plural = "Vazifa biriktiruvlari"
        unique_together = ("task", "employee")
        ordering = ["-id"]

    def __str__(self):
        return f"{self.task} → {self.employee}"
