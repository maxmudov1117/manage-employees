"""Barcha xatoliklarni yagona formatga keltiruvchi DRF exception handler."""

from rest_framework.views import exception_handler


def api_exception_handler(exc, context):
    response = exception_handler(exc, context)
    if response is None:
        return None

    detail = response.data
    message = "Xatolik yuz berdi"
    errors = None

    if isinstance(detail, dict):
        if "detail" in detail:
            message = str(detail["detail"])
        else:
            message = "Yuborilgan ma'lumotlarda xatolik bor"
            errors = detail
    elif isinstance(detail, list):
        errors = detail

    response.data = {"status": "error", "message": message}
    if errors is not None:
        response.data["errors"] = errors
    return response
