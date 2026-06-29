from django.contrib import admin
from django.contrib.auth.admin import UserAdmin as BaseUserAdmin
from import_export.admin import ImportExportModelAdmin

from django.utils.html import format_html

from .models import Branch, BalanceTransaction, FaceSample, User
from .resources import UserResource


class FaceSampleInline(admin.TabularInline):
    model = FaceSample
    extra = 1
    readonly_fields = ("preview",)

    @admin.display(description="Ko'rinishi")
    def preview(self, obj):
        if obj.image:
            return format_html('<img src="{}" style="height:80px;border-radius:6px"/>', obj.image.url)
        return "—"


@admin.register(Branch)
class BranchAdmin(admin.ModelAdmin):
    list_display = ("name", "address", "latitude", "longitude", "radius_meters")
    search_fields = ("name", "address")


@admin.register(User)
class UserAdmin(ImportExportModelAdmin, BaseUserAdmin):
    resource_class = UserResource
    inlines = [FaceSampleInline]
    list_display = (
        "username",
        "get_full_name",
        "role",
        "position",
        "branch",
        "balance",
        "is_online",
        "last_seen",
    )
    list_filter = ("role", "branch", "is_active")
    search_fields = ("username", "first_name", "last_name", "phone", "position")
    readonly_fields = ("last_seen", "last_latitude", "last_longitude")

    fieldsets = BaseUserAdmin.fieldsets + (
        (
            "Davomat profili",
            {
                "fields": (
                    "role",
                    "position",
                    "phone",
                    "birth_date",
                    "address",
                    "branch",
                    "balance",
                    "reference_image",
                    "work_start_time",
                    "work_end_time",
                    "device_id",
                    "last_seen",
                    "last_latitude",
                    "last_longitude",
                )
            },
        ),
    )
    # Hodim qo'shish (register) formasi — login+parol + barcha profil maydonlari
    add_fieldsets = (
        (
            "Kirish ma'lumotlari",
            {
                "classes": ("wide",),
                "fields": ("username", "password1", "password2"),
            },
        ),
        (
            "Shaxsiy ma'lumotlar",
            {
                "fields": (
                    "first_name",
                    "last_name",
                    "reference_image",
                    "birth_date",
                    "address",
                    "phone",
                )
            },
        ),
        (
            "Ish ma'lumotlari",
            {
                "fields": (
                    "role",
                    "position",
                    "branch",
                    "work_start_time",
                    "work_end_time",
                )
            },
        ),
    )

    @admin.display(boolean=True, description="Online")
    def is_online(self, obj):
        return obj.is_online


@admin.register(BalanceTransaction)
class BalanceTransactionAdmin(admin.ModelAdmin):
    list_display = ("user", "title", "amount", "created_at")
    list_filter = ("created_at",)
    search_fields = ("user__username", "title")
    autocomplete_fields = ("user",)
