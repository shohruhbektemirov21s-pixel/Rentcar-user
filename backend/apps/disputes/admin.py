from django.contrib import admin

from .models import Dispute


@admin.register(Dispute)
class DisputeAdmin(admin.ModelAdmin):
    list_display = (
        "id",
        "booking",
        "opened_by",
        "type",
        "status",
        "resolved_by",
        "resolved_at",
        "created_at",
    )
    list_filter = ("status", "type")
    search_fields = ("booking__id", "opened_by__phone", "reason")
    autocomplete_fields = ("booking", "opened_by", "resolved_by")
    readonly_fields = ("created_at", "updated_at")
