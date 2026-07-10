from django.contrib import admin

from .models import PushToken


@admin.register(PushToken)
class PushTokenAdmin(admin.ModelAdmin):
    list_display = ("token", "user", "platform", "is_active", "created_at")
    list_filter = ("platform", "is_active")
    search_fields = ("token", "user__phone")
    raw_id_fields = ("user",)
    readonly_fields = ("created_at", "updated_at")
