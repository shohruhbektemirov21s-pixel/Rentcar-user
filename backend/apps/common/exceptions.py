"""Yagona (bir xil shakldagi) API xato javoblari.

Barcha xatolar mijozga quyidagi ko'rinishda qaytadi:
    {"error": {"code": "not_found", "message": "...", "details": {...}}}
"""
import logging

from django.core.exceptions import ValidationError as DjangoValidationError
from django.http import Http404
from rest_framework import status
from rest_framework.exceptions import APIException
from rest_framework.response import Response
from rest_framework.views import exception_handler

logger = logging.getLogger(__name__)


class DomainError(APIException):
    """Biznes-qoida buzilishi uchun asosiy xato (service qatlamida ko'tariladi)."""

    status_code = status.HTTP_409_CONFLICT
    default_detail = "Amal bajarilmadi."
    default_code = "domain_error"


def api_exception_handler(exc, context):
    if isinstance(exc, DjangoValidationError):
        exc = APIException(detail=exc.messages, code="invalid")

    response = exception_handler(exc, context)
    if response is None:
        # DRF ushlamagan kutilmagan xato — 500, log bilan.
        logger.exception("Kutilmagan xato: %s", exc)
        return Response(
            {"error": {"code": "server_error", "message": "Ichki xatolik."}},
            status=status.HTTP_500_INTERNAL_SERVER_ERROR,
        )

    code = "error"
    detail = response.data
    if isinstance(exc, Http404):
        code = "not_found"
    elif isinstance(exc, APIException):
        code = exc.get_codes() if isinstance(exc.get_codes(), str) else exc.default_code

    message = detail.get("detail") if isinstance(detail, dict) else detail
    response.data = {
        "error": {
            "code": code,
            "message": message if not isinstance(message, dict) else "Validatsiya xatosi.",
            "details": detail if isinstance(detail, dict | list) else None,
        }
    }
    return response
