from django.contrib import admin

from .models import Booking


@admin.register(Booking)
class BookingAdmin(admin.ModelAdmin):
    list_display = ("id", "car", "renter", "status", "start_date", "end_date", "total_price")
    list_filter = ("status",)
    search_fields = ("car__plate_number", "renter__phone")
    date_hierarchy = "start_date"
    autocomplete_fields = ("car", "renter")
