from django.contrib import admin

from .models import Booking, InspectionPhoto


class InspectionPhotoInline(admin.TabularInline):
    model = InspectionPhoto
    extra = 0
    readonly_fields = ("uploaded_by", "phase", "slot", "image", "odometer_km", "created_at")
    can_delete = False


@admin.register(Booking)
class BookingAdmin(admin.ModelAdmin):
    list_display = ("id", "car", "renter", "status", "start_date", "end_date", "total_price")
    list_filter = ("status",)
    search_fields = ("car__plate_number", "renter__phone")
    date_hierarchy = "start_date"
    autocomplete_fields = ("car", "renter")
    inlines = [InspectionPhotoInline]
