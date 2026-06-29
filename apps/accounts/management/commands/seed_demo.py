from django.core.management.base import BaseCommand
from django.utils import timezone

from apps.accounts.models import BalanceTransaction, Branch, User
from apps.notifications.models import Notification
from apps.tasks.models import Task, TaskAssignment


class Command(BaseCommand):
    help = "Demo ma'lumotlar bilan bazani to'ldiradi (test uchun)."

    def handle(self, *args, **options):
        # Filial (Toshkent markazi atrofi)
        branch, _ = Branch.objects.get_or_create(
            name="Markaziy do'kon",
            defaults={
                "address": "Toshkent, Amir Temur ko'chasi",
                "latitude": 41.2994958,
                "longitude": 69.2400734,
                "radius_meters": 200,
            },
        )

        # Admin (superuser)
        if not User.objects.filter(username="admin").exists():
            admin = User.objects.create_superuser(
                username="admin",
                password="admin12345",
                first_name="Bosh",
                last_name="Admin",
                role=User.Role.ADMIN,
                position="Direktor",
                branch=branch,
            )
            self.stdout.write(self.style.SUCCESS("admin / admin12345 yaratildi"))
        else:
            admin = User.objects.get(username="admin")

        # Hodim
        emp, created = User.objects.get_or_create(
            username="javohir",
            defaults={
                "first_name": "Javohir",
                "last_name": "Hamroyev",
                "role": User.Role.EMPLOYEE,
                "position": "Sotuvchi",
                "branch": branch,
                "balance": 25450,
                "last_seen": timezone.now(),
                "last_latitude": 41.2994958,
                "last_longitude": 69.2400734,
            },
        )
        if created:
            emp.set_password("test12345")
            emp.save()
            self.stdout.write(self.style.SUCCESS("javohir / test12345 yaratildi"))

        # Vazifa + biriktiruv
        task, _ = Task.objects.get_or_create(
            title="Tozalikga Rioya hudud",
            defaults={
                "subtitle": "hududdiy tozalik",
                "report_time_type": "1 soatlik hisobot",
                "reward_amount": 2000,
                "created_by": admin,
            },
        )
        TaskAssignment.objects.get_or_create(task=task, employee=emp)

        # Tarix
        BalanceTransaction.objects.get_or_create(
            user=emp, title="kunlik topshiriq bajarildi", amount=2000
        )

        # Bildirishnoma
        Notification.objects.get_or_create(
            user=emp,
            title="Xush kelibsiz!",
            defaults={"message": "Davomat tizimiga ulandingiz.", "type": Notification.Type.INFO},
        )

        self.stdout.write(self.style.SUCCESS("Demo ma'lumotlar tayyor."))
