from django.contrib.auth.models import AbstractUser
from django.db import models


class Branch(models.Model):
    """Filial / hudud. Geofence tekshiruvi uchun markaz nuqtasi va radius."""

    name = models.CharField("Nomi", max_length=255)
    address = models.CharField("Manzil", max_length=500, blank=True)
    latitude = models.FloatField("Kenglik (lat)")
    longitude = models.FloatField("Uzunlik (lng)")
    radius_meters = models.PositiveIntegerField(
        "Ruxsat etilgan radius (metr)", default=150
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = "Filial"
        verbose_name_plural = "Filiallar"

    def __str__(self):
        return self.name


class User(AbstractUser):
    """Tizim foydalanuvchisi. role orqali mobil ilovada kerakli sahifa ochiladi."""

    class Role(models.IntegerChoices):
        EMPLOYEE = 1, "Oddiy Hodim"
        MANAGER = 2, "Menejer"
        ADMIN = 3, "Admin"

    # Username cheklovlarini olib tashlaymiz (validator va help_text yo'q)
    username = models.CharField(
        "Login",
        max_length=150,
        unique=True,
        help_text="",
        validators=[],
        error_messages={"unique": "Bu login allaqachon band."},
    )

    role = models.PositiveSmallIntegerField(
        "Rol", choices=Role.choices, default=Role.EMPLOYEE
    )
    position = models.CharField("Lavozim", max_length=255, blank=True)
    phone = models.CharField("Telefon", max_length=20, blank=True)
    birth_date = models.DateField("Tug'ilgan sana", null=True, blank=True)
    address = models.CharField("Yashash manzili", max_length=500, blank=True)

    # Ish jadvali (kunlik holatni aniqlash uchun)
    work_start_time = models.TimeField(
        "Ish boshlanish vaqti", default="09:00",
        help_text="Shu vaqtdan keyin face ID dan o'tsa — kech qoldi.",
    )
    work_end_time = models.TimeField("Ish tugash vaqti", default="18:00")
    branch = models.ForeignKey(
        Branch,
        verbose_name="Filial",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="employees",
    )
    balance = models.DecimalField(
        "Balans", max_digits=12, decimal_places=2, default=0
    )
    reference_image = models.ImageField(
        "Yuz namunasi (Face ID)", upload_to="reference_faces/", null=True, blank=True
    )

    # Oxirgi faollik / joylashuv (employees list uchun)
    last_seen = models.DateTimeField("Oxirgi faollik", null=True, blank=True)
    last_latitude = models.FloatField(null=True, blank=True)
    last_longitude = models.FloatField(null=True, blank=True)
    device_id = models.CharField("Qurilma ID", max_length=255, blank=True)

    class Meta:
        verbose_name = "Foydalanuvchi"
        verbose_name_plural = "Foydalanuvchilar"

    def __str__(self):
        full = self.get_full_name()
        return full or self.username

    @property
    def is_online(self):
        """Oxirgi 5 daqiqa ichida faollik bo'lsa online deb hisoblaymiz."""
        from django.utils import timezone
        from datetime import timedelta

        if not self.last_seen:
            return False
        return timezone.now() - self.last_seen <= timedelta(minutes=5)


class FaceSample(models.Model):
    """Hodimning qo'shimcha yuz namunalari (aniqlikni oshirish uchun).

    Har xil burchak/yorug'likdagi bir nechta rasm taqqoslashni mustahkamlaydi.
    """

    user = models.ForeignKey(
        "User",
        verbose_name="Hodim",
        on_delete=models.CASCADE,
        related_name="face_samples",
    )
    image = models.ImageField("Yuz namunasi", upload_to="reference_faces/samples/")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = "Yuz namunasi"
        verbose_name_plural = "Yuz namunalari (qo'shimcha)"

    def __str__(self):
        return f"{self.user} — namuna #{self.pk}"


class BalanceTransaction(models.Model):
    """Balans tarixi (profil sahifasidagi 'Bajarilgan ishlar' / +2000 yozuvlari)."""

    user = models.ForeignKey(
        User,
        verbose_name="Foydalanuvchi",
        on_delete=models.CASCADE,
        related_name="transactions",
    )
    title = models.CharField("Izoh", max_length=255)
    amount = models.DecimalField("Summa", max_digits=12, decimal_places=2)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = "Balans tranzaksiyasi"
        verbose_name_plural = "Balans tarixi"
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.user} — {self.amount}"
