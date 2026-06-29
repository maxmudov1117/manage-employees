from django.conf import settings
from django.utils import timezone
from drf_yasg import openapi
from drf_yasg.utils import swagger_auto_schema
from rest_framework.parsers import FormParser, MultiPartParser
from rest_framework.permissions import IsAuthenticated
from rest_framework.views import APIView

from apps.accounts.api import error, success
from apps.notifications.models import Notification

from . import face
from .models import Attendance, DailyAttendance
from .serializers import AttendanceSubmitSerializer
from .utils import check_geofence

# Yuz aniqlanmagan/xato holatlari uchun foydalanuvchiga xabar
_FACE_REASON_MESSAGES = {
    "no_face_in_submitted": "Rasmdan yuzingiz aniqlanmadi. Yorug' joyda qaytadan urinib ko'ring.",
    "no_face_in_reference": "Bazadagi namuna rasmда yuz aniqlanmadi. Admin bilan bog'laning.",
    "no_valid_reference": "Bazadagi namuna rasmlarда yuz aniqlanmadi. Admin yaxshi rasm qo'shsin.",
    "bad_submitted_image": "Rasm o'qib bo'lmadi. Qaytadan urinib ko'ring.",
    "bad_reference_image": "Bazadagi namuna rasm buzuq. Admin bilan bog'laning.",
}


class AttendanceSubmitView(APIView):
    """POST /api/attendance/submit — Face Scan rasmi + GPS bilan davomat."""

    permission_classes = [IsAuthenticated]
    parser_classes = [MultiPartParser, FormParser]

    @swagger_auto_schema(
        operation_summary="Davomat (check-in/check-out)",
        tags=["Davomat"],
        manual_parameters=[
            openapi.Parameter("image", openapi.IN_FORM, type=openapi.TYPE_FILE, required=True, description="Face Scan rasmi (JPG/PNG)"),
            openapi.Parameter("latitude", openapi.IN_FORM, type=openapi.TYPE_NUMBER, required=True, description="Kenglik"),
            openapi.Parameter("longitude", openapi.IN_FORM, type=openapi.TYPE_NUMBER, required=True, description="Uzunlik"),
            openapi.Parameter("accuracy", openapi.IN_FORM, type=openapi.TYPE_NUMBER, description="GPS aniqligi (m)"),
            openapi.Parameter("is_mock_location", openapi.IN_FORM, type=openapi.TYPE_BOOLEAN, description="Soxta GPS"),
            openapi.Parameter("device_id", openapi.IN_FORM, type=openapi.TYPE_STRING, description="Qurilma ID"),
            openapi.Parameter("type", openapi.IN_FORM, type=openapi.TYPE_STRING, required=True, enum=["check-in", "check-out"], description="check-in yoki check-out"),
        ],
        responses={
            200: openapi.Response("Davomat qabul qilindi", examples={"application/json": {
                "status": "success",
                "message": "Vaqtida keldingiz (08:30). Xayrli ish!",
                "data": {
                    "id": 11, "type": "check-in", "status": "present",
                    "daily_status": "present", "checkout_status": "none",
                    "match_percentage": 100.0, "within_geofence": True,
                    "distance_m": 2.27, "is_mock_location": False,
                    "time_logged": "2026-06-29T08:00:56Z"}}}),
            403: openapi.Response("Yuz mos kelmadi", examples={"application/json": {
                "status": "error", "message": "Yuz mos kelmadi. Bu hodimning rasmi emas.",
                "errors": {"match_percentage": 40.0, "similarity": 0.2904}}}),
            400: openapi.Response("Yuz aniqlanmadi", examples={"application/json": {
                "status": "error",
                "message": "Rasmdan yuzingiz aniqlanmadi. Yorug' joyda qaytadan urinib ko'ring."}}),
        },
    )
    def post(self, request):
        serializer = AttendanceSubmitSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data
        user = request.user

        # Geofence tekshiruvi (filial radiusiga nisbatan)
        distance_m, within = check_geofence(
            user.branch, data["latitude"], data["longitude"]
        )

        # --- Yuzni taqqoslash (Face ID) ---
        image_file = data["image"]
        match_percentage = None
        # Barcha namunalar: asosiy reference + qo'shimcha namunalar
        references = []
        if user.reference_image:
            references.append(user.reference_image.path)
        references += [s.image.path for s in user.face_samples.all()]

        if face.is_available() and references:
            image_bytes = image_file.read()
            image_file.seek(0)  # saqlash uchun fayl ko'rsatkichini qaytaramiz
            result = face.compare_best(image_bytes, references)
            if not result["ok"]:
                # Texnik xato yoki yuz topilmadi — rad etamiz, saqlamaymiz
                msg = _FACE_REASON_MESSAGES.get(
                    result["reason"], "Yuzni tekshirib bo'lmadi. Qaytadan urinib ko'ring."
                )
                return error(msg, status=400)
            match_percentage = result["match_percentage"]
            if not result["match"]:
                # Yuz mos kelmadi — davomat qabul qilinmaydi
                return error(
                    "Yuz mos kelmadi. Bu hodimning rasmi emas.",
                    status=403,
                    errors={
                        "match_percentage": match_percentage,
                        "similarity": result["similarity"],
                    },
                )
        elif not references:
            # Namuna rasm yo'q — sozlamaga qarab qabul qilamiz yoki rad etamiz
            if not settings.FACE_ALLOW_WITHOUT_REFERENCE:
                return error(
                    "Sizда yuz namunasi yo'q. Admin yuz rasmingizni qo'shishi kerak.",
                    status=400,
                )

        attendance = Attendance.objects.create(
            user=user,
            type=data["type"],
            image=image_file,
            latitude=data["latitude"],
            longitude=data["longitude"],
            accuracy=data.get("accuracy"),
            is_mock_location=data.get("is_mock_location", False),
            device_id=data.get("device_id", ""),
            within_geofence=within,
            distance_m=distance_m,
            match_percentage=match_percentage,
        )

        # Kunlik holatni (jurnal) yangilaymiz
        today = timezone.localdate()
        daily, _ = DailyAttendance.objects.get_or_create(
            employee=user, date=today
        )
        if data["type"] == Attendance.Type.CHECK_IN:
            if daily.check_in_at is None:
                daily.check_in_at = attendance.created_at
        else:  # check-out — eng oxirgisini saqlaymiz
            daily.check_out_at = attendance.created_at
        daily.recompute()
        daily.save()

        # Foydalanuvchining oxirgi joylashuvi/faolligini yangilaymiz
        user.last_seen = timezone.now()
        user.last_latitude = data["latitude"]
        user.last_longitude = data["longitude"]
        if data.get("device_id"):
            user.device_id = data["device_id"]
        user.save(
            update_fields=[
                "last_seen",
                "last_latitude",
                "last_longitude",
                "device_id",
            ]
        )

        # Soxta GPS yoki hudud tashqarisi — loglash uchun ogohlantirish
        if data.get("is_mock_location"):
            Notification.objects.create(
                user=user,
                title="Soxta GPS aniqlandi",
                message="Davomat soxta joylashuv (mock location) bilan yuborildi.",
                type=Notification.Type.WARNING,
            )

        # Holatga mos xabar (mobil ilova foydalanuvchiga ko'rsatadi)
        local_time = timezone.localtime(attendance.created_at).strftime("%H:%M")
        if data["type"] == Attendance.Type.CHECK_IN:
            if daily.status == DailyAttendance.Status.LATE:
                message = f"Kech qoldingiz. Soat {local_time} da keldingiz."
            else:
                message = f"Vaqtida keldingiz ({local_time}). Xayrli ish!"
            status_value = daily.status
        else:  # check-out
            if daily.checkout_status == DailyAttendance.CheckoutStatus.EARLY:
                message = f"Belgilangan vaqtdan erta ketyapsiz ({local_time})."
            else:
                message = f"Ish kuningiz yakunlandi ({local_time}). Xayrli kun!"
            status_value = daily.checkout_status

        # Hudud tashqarisida bo'lsa qo'shimcha ogohlantirish
        if not within and user.branch is not None:
            message += " Diqqat: belgilangan hududdan tashqaridasiz."

        return success(
            {
                "id": attendance.id,
                "type": attendance.type,
                "status": status_value,
                "daily_status": daily.status,
                "checkout_status": daily.checkout_status,
                "match_percentage": attendance.match_percentage,
                "within_geofence": attendance.within_geofence,
                "distance_m": attendance.distance_m,
                "is_mock_location": attendance.is_mock_location,
                "time_logged": attendance.created_at.strftime("%Y-%m-%dT%H:%M:%SZ"),
            },
            message=message,
        )
