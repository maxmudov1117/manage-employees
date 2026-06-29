from django.contrib import admin
from django.http import HttpResponse
from django.utils import timezone
from django.utils.html import format_html

from .models import Attendance, DailyAttendance


@admin.action(description="Tanlanganlarni Excel (.xlsx) ga eksport qilish")
def export_daily_to_excel(modeladmin, request, queryset):
    import openpyxl
    from openpyxl.styles import Font, PatternFill

    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "Davomat"

    headers = ["Sana", "Hodim", "Lavozim", "Filial", "Kelish holati", "Kelgan", "Ketgan", "Ketish holati"]
    ws.append(headers)
    header_fill = PatternFill("solid", fgColor="2F5496")
    for cell in ws[1]:
        cell.font = Font(bold=True, color="FFFFFF")
        cell.fill = header_fill

    status_fill = {
        DailyAttendance.Status.PRESENT: "C6EFCE",
        DailyAttendance.Status.LATE: "FFEB9C",
        DailyAttendance.Status.ABSENT: "FFC7CE",
    }

    for d in queryset.select_related("employee", "employee__branch"):
        ci = timezone.localtime(d.check_in_at).strftime("%H:%M") if d.check_in_at else "—"
        co = timezone.localtime(d.check_out_at).strftime("%H:%M") if d.check_out_at else "—"
        ws.append([
            d.date.strftime("%Y-%m-%d"),
            d.employee.get_full_name() or d.employee.username,
            d.employee.position or "—",
            d.employee.branch.name if d.employee.branch else "—",
            d.get_status_display(),
            ci,
            co,
            d.get_checkout_status_display(),
        ])
        fill = status_fill.get(d.status)
        if fill:
            ws.cell(row=ws.max_row, column=5).fill = PatternFill("solid", fgColor=fill)

    for col, width in zip("ABCDEFGH", (12, 24, 20, 18, 14, 10, 10, 16)):
        ws.column_dimensions[col].width = width

    response = HttpResponse(
        content_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
    )
    today = timezone.localdate().strftime("%Y-%m-%d")
    response["Content-Disposition"] = f'attachment; filename="davomat_{today}.xlsx"'
    wb.save(response)
    return response


@admin.register(DailyAttendance)
class DailyAttendanceAdmin(admin.ModelAdmin):
    list_display = (
        "date",
        "employee",
        "status_badge",
        "check_in_local",
        "check_out_local",
        "checkout_status",
    )
    list_filter = ("status", "checkout_status", "date", "employee__branch")
    search_fields = ("employee__username", "employee__first_name", "employee__last_name")
    date_hierarchy = "date"
    autocomplete_fields = ("employee",)
    actions = [export_daily_to_excel]

    @admin.display(description="Holat", ordering="status")
    def status_badge(self, obj):
        colors = {
            DailyAttendance.Status.PRESENT: "#1a7f37",
            DailyAttendance.Status.LATE: "#9a6700",
            DailyAttendance.Status.ABSENT: "#cf222e",
        }
        return format_html(
            '<b style="color:{}">{}</b>',
            colors.get(obj.status, "#000"),
            obj.get_status_display(),
        )

    @admin.display(description="Kelgan")
    def check_in_local(self, obj):
        return timezone.localtime(obj.check_in_at).strftime("%H:%M") if obj.check_in_at else "—"

    @admin.display(description="Ketgan")
    def check_out_local(self, obj):
        return timezone.localtime(obj.check_out_at).strftime("%H:%M") if obj.check_out_at else "—"


@admin.register(Attendance)
class AttendanceAdmin(admin.ModelAdmin):
    list_display = (
        "user",
        "type",
        "created_at",
        "within_geofence",
        "is_mock_location",
        "distance_m",
        "match_percentage",
    )
    list_filter = ("type", "within_geofence", "is_mock_location", "created_at")
    search_fields = ("user__username", "user__first_name", "user__last_name")
    readonly_fields = (
        "created_at",
        "image_preview",
        "within_geofence",
        "distance_m",
    )
    autocomplete_fields = ("user",)

    @admin.display(description="Rasm")
    def image_preview(self, obj):
        if obj.image:
            return format_html(
                '<img src="{}" style="max-height:200px;border-radius:8px;" />',
                obj.image.url,
            )
        return "—"
