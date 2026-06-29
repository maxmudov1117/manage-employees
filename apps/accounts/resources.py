"""Excel/CSV import-export uchun resurslar (django-import-export)."""

from import_export import fields, resources
from import_export.widgets import ForeignKeyWidget

from .models import Branch, User

DEFAULT_PASSWORD = "shefmat123"  # Import paytida parol berilmasa shu qo'yiladi


class UserResource(resources.ModelResource):
    """Xodimlarni Excel orqali ommaviy import/export qilish.

    Excel ustunlari: username, password, first_name, last_name, role,
    position, phone, birth_date, address, branch (filial NOMI),
    work_start_time, work_end_time, balance.
    """

    branch = fields.Field(
        column_name="branch",
        attribute="branch",
        widget=ForeignKeyWidget(Branch, field="name"),
    )

    class Meta:
        model = User
        import_id_fields = ("username",)
        skip_unchanged = True
        report_skipped = True
        fields = (
            "id",
            "username",
            "first_name",
            "last_name",
            "role",
            "position",
            "phone",
            "birth_date",
            "address",
            "branch",
            "work_start_time",
            "work_end_time",
            "balance",
        )
        export_order = fields

    def before_save_instance(self, instance, row, **kwargs):
        """Yangi xodimga parol o'rnatamiz (Excel'dagi 'password' yoki standart)."""
        if instance.pk:
            return  # mavjud foydalanuvchi — parolga tegmaymiz
        raw_password = None
        if hasattr(row, "get"):
            raw_password = row.get("password") or row.get("parol")
        instance.set_password(str(raw_password) if raw_password else DEFAULT_PASSWORD)
        if not instance.role:
            instance.role = User.Role.EMPLOYEE
