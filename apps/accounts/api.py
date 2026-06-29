"""Mobil ilova kutadigan yagona JSON javob formati uchun yordamchilar."""

from rest_framework.response import Response


def success(data=None, message=None, status=200):
    payload = {"status": "success"}
    if message is not None:
        payload["message"] = message
    payload["data"] = data if data is not None else {}
    return Response(payload, status=status)


def error(message, status=400, code=None, errors=None):
    payload = {"status": "error", "message": message}
    if code is not None:
        payload["code"] = code
    if errors is not None:
        payload["errors"] = errors
    return Response(payload, status=status)
