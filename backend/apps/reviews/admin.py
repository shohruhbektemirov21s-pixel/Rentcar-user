from django.contrib import admin

from .models import Review


@admin.register(Review)
class ReviewAdmin(admin.ModelAdmin):
    list_display = ("id", "booking", "author", "target", "rating", "created_at")
    list_filter = ("rating",)
    search_fields = ("booking__id", "author__phone", "target__phone", "text")
    autocomplete_fields = ("booking", "author", "target")
    readonly_fields = ("created_at", "updated_at")
