from django.conf import settings
from django.db import models


class Attendance(models.Model):
    """Davomat yozuvi: check-in / check-out, rasm, GPS va geofence natijasi."""

    class Type(models.TextChoices):
        CHECK_IN = "check-in", "Kelish"
        CHECK_OUT = "check-out", "Ketish"

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        verbose_name="Hodim",
        on_delete=models.CASCADE,
        related_name="attendances",
    )
    type = models.CharField("Turi", max_length=20, choices=Type.choices)
    image = models.ImageField("Face Scan rasmi", upload_to="attendance/%Y/%m/%d/")

    latitude = models.FloatField("Kenglik")
    longitude = models.FloatField("Uzunlik")
    accuracy = models.FloatField("GPS aniqligi (m)", null=True, blank=True)
    is_mock_location = models.BooleanField("Soxta GPS (mock)", default=False)
    device_id = models.CharField("Qurilma ID", max_length=255, blank=True)

    # Backend tomonidan hisoblanadigan natijalar
    match_percentage = models.FloatField(
        "Yuz mosligi (%)", null=True, blank=True,
        help_text="Face Recognition natijasi. MVP'da bo'sh qoladi.",
    )
    within_geofence = models.BooleanField("Hudud ichida", default=False)
    distance_m = models.FloatField(
        "Filialgacha masofa (m)", null=True, blank=True
    )

    created_at = models.DateTimeField("Vaqt", auto_now_add=True)

    class Meta:
        verbose_name = "Davomat"
        verbose_name_plural = "Davomatlar"
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.user} — {self.get_type_display()} — {self.created_at:%Y-%m-%d %H:%M}"


class DailyAttendance(models.Model):
    """Bir hodimning bir kunlik yakuniy holati (admin ko'rish/Excel uchun)."""

    class Status(models.TextChoices):
        PRESENT = "present", "Keldi"
        LATE = "late", "Kech qoldi"
        ABSENT = "absent", "Kelmadi"

    class CheckoutStatus(models.TextChoices):
        ON_TIME = "on_time", "O'z vaqtida ketdi"
        EARLY = "early", "Erta ketdi"
        NONE = "none", "Ketmadi"

    employee = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        verbose_name="Hodim",
        on_delete=models.CASCADE,
        related_name="daily_attendances",
    )
    date = models.DateField("Sana")
    check_in_at = models.DateTimeField("Kelgan vaqti", null=True, blank=True)
    check_out_at = models.DateTimeField("Ketgan vaqti", null=True, blank=True)
    status = models.CharField(
        "Kelish holati", max_length=20, choices=Status.choices, default=Status.ABSENT
    )
    checkout_status = models.CharField(
        "Ketish holati", max_length=20,
        choices=CheckoutStatus.choices, default=CheckoutStatus.NONE,
    )

    class Meta:
        verbose_name = "Kunlik davomat"
        verbose_name_plural = "Kunlik davomat (jurnal)"
        unique_together = ("employee", "date")
        ordering = ["-date", "employee"]

    def __str__(self):
        return f"{self.employee} — {self.date} — {self.get_status_display()}"

    @staticmethod
    def _add_minutes(t, minutes):
        """time obyektiga daqiqa qo'shadi."""
        from datetime import datetime, timedelta

        return (datetime.combine(datetime.min, t) + timedelta(minutes=minutes)).time()

    def recompute(self):
        """Grace (1 soatlik oyna) bilan kelish va ketish holatini hisoblaydi."""
        from django.conf import settings
        from django.utils import timezone

        in_grace = settings.ATTENDANCE_LATE_GRACE_MINUTES
        out_grace = settings.ATTENDANCE_CHECKOUT_GRACE_MINUTES

        # --- Kelish holati ---
        if self.check_in_at is None and self.check_out_at is None:
            self.status = self.Status.ABSENT
        elif self.check_in_at is not None:
            start = self.employee.work_start_time
            check_in_local = timezone.localtime(self.check_in_at).time()
            # Ish boshlanish vaqtidan keyin grace (1 soat) ichida o'tsa — "keldi"
            deadline = self._add_minutes(start, in_grace) if start else None
            self.status = (
                self.Status.LATE if deadline and check_in_local > deadline
                else self.Status.PRESENT
            )
        else:
            # check-out bor, check-in yo'q — keldi deb hisoblaymiz
            self.status = self.Status.PRESENT

        # --- Ketish holati ---
        if self.check_out_at is None:
            self.checkout_status = self.CheckoutStatus.NONE
        else:
            end = self.employee.work_end_time
            check_out_local = timezone.localtime(self.check_out_at).time()
            # Ish tugash vaqtidan grace (1 soat) oldin ketsa — "erta ketdi"
            earliest = self._add_minutes(end, -out_grace) if end else None
            self.checkout_status = (
                self.CheckoutStatus.EARLY if earliest and check_out_local < earliest
                else self.CheckoutStatus.ON_TIME
            )
