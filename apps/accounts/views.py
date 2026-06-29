from django.contrib.auth import authenticate
from django.db.models import Q
from django.utils import timezone
from drf_yasg import openapi
from drf_yasg.utils import swagger_auto_schema
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.views import APIView
from rest_framework_simplejwt.tokens import RefreshToken

from .api import error, success
from .models import User
from .serializers import (
    ChangePasswordSerializer,
    LoginSerializer,
    UserSerializer,
)


class LoginView(APIView):
    """POST /api/auth/login — username/email/telefon + parol orqali kirish."""

    permission_classes = [AllowAny]

    @swagger_auto_schema(
        request_body=LoginSerializer,
        operation_summary="Tizimga kirish (login)",
        tags=["Auth"],
        responses={
            200: openapi.Response("Muvaffaqiyatli kirish", examples={"application/json": {
                "status": "success",
                "data": {
                    "token": "eyJhbGciOiJIUzI1NiIs...",
                    "refresh": "eyJhbGciOiJIUzI1NiIs...",
                    "user": {"id": 9, "first_name": "Lazizbek", "last_name": "Tojiboyev",
                             "role": 1, "position": "Himoyachi", "branch_id": 1},
                }}}),
            401: openapi.Response("Login yoki parol noto'g'ri", examples={"application/json": {
                "status": "error", "message": "Login yoki parol noto'g'ri"}}),
            400: openapi.Response("Validatsiya xatosi", examples={"application/json": {
                "status": "error", "message": "Yuborilgan ma'lumotlarda xatolik bor",
                "errors": {"username": ["Ushbu maydon to'ldirilishi shart."]}}}),
        },
    )
    def post(self, request):
        serializer = LoginSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        login = serializer.validated_data["username"]
        password = serializer.validated_data["password"]

        # username / email / telefon raqam bo'yicha foydalanuvchini topamiz
        user_obj = (
            User.objects.filter(
                Q(username=login) | Q(email__iexact=login) | Q(phone=login)
            )
            .first()
        )

        user = None
        if user_obj:
            user = authenticate(request, username=user_obj.username, password=password)

        if user is None:
            return error("Login yoki parol noto'g'ri", status=401)
        if not user.is_active:
            return error("Hisob bloklangan", status=403)

        user.last_seen = timezone.now()
        user.save(update_fields=["last_seen"])

        token = RefreshToken.for_user(user)
        return success(
            {
                "token": str(token.access_token),
                "refresh": str(token),
                "user": UserSerializer(user).data,
            }
        )


class LogoutView(APIView):
    """POST /api/auth/logout — refresh tokenni blacklistsiz, oddiy tasdiq."""

    permission_classes = [IsAuthenticated]

    @swagger_auto_schema(
        operation_summary="Tizimdan chiqish (logout)", tags=["Auth"],
        responses={200: openapi.Response("Chiqildi", examples={"application/json": {
            "status": "success", "message": "Tizimdan chiqildi", "data": {}}})},
    )
    def post(self, request):
        return success(message="Tizimdan chiqildi")


class ChangePasswordView(APIView):
    """POST /api/auth/change-password — yangi parol o'rnatish (eski parol so'ralmaydi).

    - user_id berilmasa — o'z parolini o'zgartiradi.
    - user_id berilsa — faqat admin/menejer boshqa hodim parolini tiklay oladi.
    """

    permission_classes = [IsAuthenticated]

    @swagger_auto_schema(
        request_body=ChangePasswordSerializer,
        operation_summary="Parolni yangilash",
        tags=["Auth"],
        responses={
            200: openapi.Response("Parol yangilandi", examples={"application/json": {
                "status": "success", "message": "Parol yangilandi", "data": {}}}),
            403: openapi.Response("Ruxsat yo'q", examples={"application/json": {
                "status": "error", "message": "Boshqa hodim parolini o'zgartirishga ruxsat yo'q"}}),
            404: openapi.Response("Hodim topilmadi", examples={"application/json": {
                "status": "error", "message": "Hodim topilmadi"}}),
        },
    )
    def post(self, request):
        serializer = ChangePasswordSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        new_password = serializer.validated_data["new_password"]
        user_id = serializer.validated_data.get("user_id")

        target = request.user
        if user_id and user_id != request.user.id:
            # Boshqaning parolini faqat admin/menejer tiklay oladi
            if request.user.role not in (User.Role.MANAGER, User.Role.ADMIN):
                return error("Boshqa hodim parolini o'zgartirishga ruxsat yo'q", status=403)
            target = User.objects.filter(id=user_id).first()
            if target is None:
                return error("Hodim topilmadi", status=404)

        target.set_password(new_password)
        target.save(update_fields=["password"])
        return success(message="Parol yangilandi")
