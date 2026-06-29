"""
Django settings for config project (Shefmat Davomat Backend).
"""

import os
from datetime import timedelta
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent


def env(key, default=None):
    return os.environ.get(key, default)


def env_bool(key, default=False):
    val = os.environ.get(key)
    if val is None:
        return default
    return val.lower() in ("1", "true", "yes", "on")


SECRET_KEY = env(
    "DJANGO_SECRET_KEY",
    "django-insecure-mqq_tgi0bw$idpj0_2h+4jhsz)s6b0wwzk^pn7w#ja_m-(!4e9",
)

DEBUG = env_bool("DJANGO_DEBUG", True)

ALLOWED_HOSTS = env("DJANGO_ALLOWED_HOSTS", "*").split(",")


INSTALLED_APPS = [
    # Admin dizayni (admin'dan oldin turishi shart)
    "jazzmin",
    "django.contrib.admin",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",
    # Third-party
    "rest_framework",
    "rest_framework_simplejwt",
    "corsheaders",
    "drf_yasg",
    "import_export",
    # Local apps
    "apps.accounts",
    "apps.attendance",
    "apps.tasks",
    "apps.notifications",
    "apps.dashboard",
]

MIDDLEWARE = [
    "corsheaders.middleware.CorsMiddleware",
    "django.middleware.security.SecurityMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
]

ROOT_URLCONF = "config.urls"

TEMPLATES = [
    {
        "BACKEND": "django.template.backends.django.DjangoTemplates",
        "DIRS": [],
        "APP_DIRS": True,
        "OPTIONS": {
            "context_processors": [
                "django.template.context_processors.request",
                "django.contrib.auth.context_processors.auth",
                "django.contrib.messages.context_processors.messages",
            ],
        },
    },
]

WSGI_APPLICATION = "config.wsgi.application"


# Database — SQLite (dev). Postgres uchun DJANGO_DB_ENGINE=postgres bo'lsa o'tadi.
if env("DJANGO_DB_ENGINE") == "postgres":
    DATABASES = {
        "default": {
            "ENGINE": "django.db.backends.postgresql",
            "NAME": env("DJANGO_DB_NAME", "shefmat"),
            "USER": env("DJANGO_DB_USER", "postgres"),
            "PASSWORD": env("DJANGO_DB_PASSWORD", ""),
            "HOST": env("DJANGO_DB_HOST", "127.0.0.1"),
            "PORT": env("DJANGO_DB_PORT", "5432"),
        }
    }
else:
    DATABASES = {
        "default": {
            "ENGINE": "django.db.backends.sqlite3",
            "NAME": BASE_DIR / "db.sqlite3",
        }
    }


AUTH_USER_MODEL = "accounts.User"

# Parol cheklovlari olib tashlandi (ixtiyoriy parol kiritish mumkin)
AUTH_PASSWORD_VALIDATORS = []


LANGUAGE_CODE = "uz"
TIME_ZONE = "Asia/Tashkent"
USE_I18N = True
USE_TZ = True


STATIC_URL = "static/"
STATIC_ROOT = BASE_DIR / "staticfiles"
STATICFILES_DIRS = [BASE_DIR / "static"]

MEDIA_URL = "/media/"
MEDIA_ROOT = BASE_DIR / "media"

DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"


# ---------------------------------------------------------------------------
# Django REST Framework + JWT
# ---------------------------------------------------------------------------
REST_FRAMEWORK = {
    "DEFAULT_AUTHENTICATION_CLASSES": (
        "rest_framework_simplejwt.authentication.JWTAuthentication",
    ),
    "DEFAULT_PERMISSION_CLASSES": (
        "rest_framework.permissions.IsAuthenticated",
    ),
    "DEFAULT_RENDERER_CLASSES": (
        "rest_framework.renderers.JSONRenderer",
    ),
    "EXCEPTION_HANDLER": "apps.accounts.exceptions.api_exception_handler",
}

# ---------------------------------------------------------------------------
# Face recognition (OpenCV SFace)
# ---------------------------------------------------------------------------
FACE_RECOGNITION_ENABLED = env_bool("FACE_RECOGNITION_ENABLED", True)
# Bir xil shaxs uchun kosinus chegarasi (yuqori = qattiqroq). OpenCV std 0.363.
# Pastroq (0.30-0.34) qulayroq taniydi (davomat uchun mos). Juda past = xato qabul.
FACE_MATCH_COSINE_THRESHOLD = float(env("FACE_MATCH_COSINE_THRESHOLD", "0.363"))
# YuNet aniqlash chegarasi (past = qiyin sharoitда ham yuz topadi)
FACE_DETECT_SCORE = float(env("FACE_DETECT_SCORE", "0.6"))
# Aniqlash uchun rasm maksimal tomoni (px)
FACE_MAX_SIDE = int(env("FACE_MAX_SIDE", "1024"))
# Reference rasmi yo'q hodimni qabul qilaveramizmi (True) yoki rad etamizmi (False)
FACE_ALLOW_WITHOUT_REFERENCE = env_bool("FACE_ALLOW_WITHOUT_REFERENCE", True)


# ---------------------------------------------------------------------------
# Davomat oynasi (grace) — face ID dan o'tish uchun ruxsat etilgan vaqt
# ---------------------------------------------------------------------------
# Kelish: ish boshlanish vaqtidan keyin shu daqiqa ichida o'tsa "keldi",
#         o'tib ketsa "kech qoldi".
ATTENDANCE_LATE_GRACE_MINUTES = int(env("ATTENDANCE_LATE_GRACE_MINUTES", "60"))
# Ketish: ish tugash vaqti atrofidagi shu daqiqalik oyna ichida o'tsa "o'z vaqtida ketdi".
ATTENDANCE_CHECKOUT_GRACE_MINUTES = int(env("ATTENDANCE_CHECKOUT_GRACE_MINUTES", "60"))


SIMPLE_JWT = {
    "ACCESS_TOKEN_LIFETIME": timedelta(days=7),
    "REFRESH_TOKEN_LIFETIME": timedelta(days=30),
    "AUTH_HEADER_TYPES": ("Bearer",),
    "USER_ID_FIELD": "id",
    "USER_ID_CLAIM": "user_id",
}


# Swagger / drf-yasg — Bearer token bilan avtorizatsiya
SWAGGER_SETTINGS = {
    "SECURITY_DEFINITIONS": {
        "Bearer": {
            "type": "apiKey",
            "name": "Authorization",
            "in": "header",
            "description": "JWT token. Format: 'Bearer <token>'",
        }
    },
    "USE_SESSION_AUTH": False,
}


# ---------------------------------------------------------------------------
# Jazzmin — admin panel dizayni
# ---------------------------------------------------------------------------
JAZZMIN_SETTINGS = {
    "site_title": "Shefmat Admin",
    "site_header": "Shefmat Davomat",
    "site_brand": "Shefmat",
    "welcome_sign": "Shefmat Davomat boshqaruv paneliga xush kelibsiz",
    "copyright": "Shefmat",
    "search_model": ["accounts.User", "attendance.DailyAttendance"],
    "topmenu_links": [
        {"name": "Bosh sahifa", "url": "admin:index"},
        {"name": "Swagger API", "url": "/swagger/", "new_window": True},
    ],
    "icons": {
        "accounts.User": "fas fa-user-tie",
        "accounts.Branch": "fas fa-building",
        "accounts.BalanceTransaction": "fas fa-wallet",
        "attendance.Attendance": "fas fa-camera",
        "attendance.DailyAttendance": "fas fa-calendar-check",
        "tasks.Task": "fas fa-tasks",
        "tasks.TaskAssignment": "fas fa-user-check",
        "notifications.Notification": "fas fa-bell",
        "auth.Group": "fas fa-users",
    },
    "order_with_respect_to": [
        "accounts",
        "attendance",
        "tasks",
        "notifications",
    ],
    "default_icon_parents": "fas fa-angle-right",
    "default_icon_children": "far fa-circle",
    "related_modal_active": True,
    # Minimalistik: ortiqcha brending va UI-builderni o'chiramiz
    "show_ui_builder": False,
    "changeform_format": "single",
    "custom_css": "css/admin_minimal.css",
}

JAZZMIN_UI_TWEAKS = {
    # Minimalistik, oq fon
    "theme": "default",
    "default_theme_mode": "light",
    "navbar": "navbar-white navbar-light",
    "no_navbar_border": True,
    "navbar_fixed": True,
    "layout_boxed": False,
    "footer_fixed": False,
    "sidebar_fixed": True,
    "sidebar": "sidebar-light-primary",
    "sidebar_nav_flat_style": True,
    "sidebar_nav_compact_style": True,
    "sidebar_disable_expand": False,
    "brand_colour": "navbar-white",
    "accent": "accent-primary",
    "body_small_text": False,
    "actions_sticky_top": True,
    "button_classes": {
        "primary": "btn-outline-primary",
        "success": "btn-outline-success",
        "info": "btn-outline-info",
        "warning": "btn-outline-warning",
        "danger": "btn-outline-danger",
    },
}

# Import-Export — faqat Excel (.xlsx) va CSV
from import_export.formats.base_formats import CSV, XLSX  # noqa: E402

IMPORT_EXPORT_FORMATS = [XLSX, CSV]
IMPORT_EXPORT_SKIP_ADMIN_LOG = False


# CORS — mobil ilova uchun ochiq (prodda DJANGO_CORS_ORIGINS bilan cheklang)
_cors_origins = env("DJANGO_CORS_ORIGINS")
if _cors_origins:
    CORS_ALLOWED_ORIGINS = _cors_origins.split(",")
else:
    CORS_ALLOW_ALL_ORIGINS = True


# CSRF — admin panel POST uchun (DEBUG=False da kerak).
# DJANGO_CSRF_TRUSTED_ORIGINS berilsa o'sha; bo'lmasa ALLOWED_HOSTS dan tuziladi.
_csrf = env("DJANGO_CSRF_TRUSTED_ORIGINS")
if _csrf:
    CSRF_TRUSTED_ORIGINS = _csrf.split(",")
else:
    CSRF_TRUSTED_ORIGINS = []
    for _h in ALLOWED_HOSTS:
        _h = _h.strip()
        if _h and _h != "*":
            CSRF_TRUSTED_ORIGINS += [f"http://{_h}", f"https://{_h}"]

# nginx proxy ortida HTTPS ni to'g'ri aniqlash uchun
SECURE_PROXY_SSL_HEADER = ("HTTP_X_FORWARDED_PROTO", "https")
