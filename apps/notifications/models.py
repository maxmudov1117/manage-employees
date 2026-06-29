from django.conf import settings
from django.db import models


class Notification(models.Model):
    """Foydalanuvchiga yuboriladigan bildirishnoma."""

    class Type(models.TextChoices):
        INFO = "info", "Ma'lumot"
        TASK = "task", "Vazifa"
        ATTENDANCE = "attendance", "Davomat"
        WARNING = "warning", "Ogohlantirish"

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        verbose_name="Foydalanuvchi",
        on_delete=models.CASCADE,
        related_name="notifications",
    )
    title = models.CharField("Sarlavha", max_length=255)
    message = models.TextField("Matn", blank=True)
    type = models.CharField(
        "Turi", max_length=20, choices=Type.choices, default=Type.INFO
    )
    is_read = models.BooleanField("O'qilgan", default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = "Bildirishnoma"
        verbose_name_plural = "Bildirishnomalar"
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.user} — {self.title}"
