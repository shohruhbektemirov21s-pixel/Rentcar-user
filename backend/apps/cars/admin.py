from django.contrib import admin
from django.contrib.gis.admin import GISModelAdmin

from .models import Car, CarPhoto


class CarPhotoInline(admin.TabularInline):
    model = CarPhoto
    extra = 1


@admin.register(Car)
class CarAdmin(GISModelAdmin):
    list_display = ("brand", "model", "plate_number", "price_per_day", "status", "owner")
    list_filter = ("status", "brand")
    search_fields = ("brand", "model", "plate_number")
    autocomplete_fields = ("owner",)
    inlines = [CarPhotoInline]
