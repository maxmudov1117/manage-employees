from datetime import datetime

from django.core.management.base import BaseCommand
from django.utils import timezone

from apps.accounts.models import User
from apps.attendance.models import DailyAttendance


class Command(BaseCommand):
    help = (
        "Berilgan sana uchun face ID dan o'tmagan hodimlarni 'Kelmadi' deb belgilaydi. "
        "Har kuni ish kuni oxirida (cron) ishga tushiriladi."
    )

    def add_arguments(self, parser):
        parser.add_argument(
            "--date",
            help="YYYY-MM-DD. Berilmasa — bugungi kun.",
            default=None,
        )

    def handle(self, *args, **options):
        if options["date"]:
            date = datetime.strptime(options["date"], "%Y-%m-%d").date()
        else:
            date = timezone.localdate()

        employees = User.objects.filter(role=User.Role.EMPLOYEE, is_active=True)
        created = 0
        for emp in employees:
            obj, was_created = DailyAttendance.objects.get_or_create(
                employee=emp,
                date=date,
                defaults={"status": DailyAttendance.Status.ABSENT},
            )
            if was_created:
                created += 1

        self.stdout.write(
            self.style.SUCCESS(
                f"{date}: {created} ta hodim 'Kelmadi' deb belgilandi "
                f"({employees.count()} hodimdan)."
            )
        )
