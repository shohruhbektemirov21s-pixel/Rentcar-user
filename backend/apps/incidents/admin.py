from django.contrib import admin

from .models import Incident, IncidentPhoto


class IncidentPhotoInline(admin.TabularInline):
    model = IncidentPhoto
    extra = 1


@admin.register(Incident)
class IncidentAdmin(admin.ModelAdmin):
    list_display = ("booking", "type", "amount", "created_by", "created_at")
    list_filter = ("type",)
    inlines = [IncidentPhotoInline]
