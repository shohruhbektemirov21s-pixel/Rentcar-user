from django.contrib import admin
from django.contrib.gis.admin import GISModelAdmin

from .models import Car, CarBlockedDate, CarPhoto


class CarPhotoInline(admin.TabularInline):
    model = CarPhoto
    extra = 1


class CarBlockedDateInline(admin.TabularInline):
    model = CarBlockedDate
    extra = 0


@admin.register(Car)
class CarAdmin(GISModelAdmin):
    list_display = ("brand", "model", "plate_number", "price_per_day", "status", "owner")
    list_filter = ("status", "brand")
    search_fields = ("brand", "model", "plate_number")
    autocomplete_fields = ("owner",)
    inlines = [CarPhotoInline, CarBlockedDateInline]


@admin.register(CarBlockedDate)
class CarBlockedDateAdmin(admin.ModelAdmin):
    list_display = ("car", "start_date", "end_date", "reason", "created_at")
    search_fields = ("car__plate_number",)
    autocomplete_fields = ("car",)
