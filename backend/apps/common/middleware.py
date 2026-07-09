"""So'rov korrelatsiyasi va strukturaviy logging (observability, A4).

`RequestIDMiddleware` har so'rovga yagona `request_id` beradi (yoki
`X-Request-ID` sarlavhasidan oladi) va uni javob sarlavhasiga qaytaradi.
Log yozuvlariga bu id `RequestIDLogFilter` orqali qo'shiladi — shu bilan
bitta so'rov/booking bo'yicha barcha loglarni bog'lab qidirish mumkin.
"""
import contextvars
import json
import logging
import uuid

_request_id: contextvars.ContextVar[str] = contextvars.ContextVar("request_id", default="-")


def get_request_id() -> str:
    return _request_id.get()


class RequestIDMiddleware:
    HEADER = "HTTP_X_REQUEST_ID"

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        rid = request.META.get(self.HEADER) or uuid.uuid4().hex
        token = _request_id.set(rid)
        request.request_id = rid
        try:
            response = self.get_response(request)
        finally:
            _request_id.reset(token)
        response["X-Request-ID"] = rid
        return response


class RequestIDLogFilter(logging.Filter):
    """Har log yozuviga joriy `request_id`ni qo'shadi."""

    def filter(self, record: logging.LogRecord) -> bool:
        record.request_id = get_request_id()
        return True


class JSONLogFormatter(logging.Formatter):
    """Bitta qatorli JSON log — log yig'gichlar (Loki/ELK/Sentry) uchun."""

    def format(self, record: logging.LogRecord) -> str:
        payload = {
            "ts": self.formatTime(record),
            "level": record.levelname,
            "logger": record.name,
            "request_id": getattr(record, "request_id", "-"),
            "message": record.getMessage(),
        }
        if record.exc_info:
            payload["exc"] = self.formatException(record.exc_info)
        return json.dumps(payload, ensure_ascii=False)
