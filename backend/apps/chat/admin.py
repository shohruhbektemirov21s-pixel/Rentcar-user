from django.contrib import admin

from .models import ChatRoom, Message


class MessageInline(admin.TabularInline):
    model = Message
    extra = 0
    fields = ("sender", "text", "image", "is_read", "created_at")
    readonly_fields = ("created_at",)


@admin.register(ChatRoom)
class ChatRoomAdmin(admin.ModelAdmin):
    list_display = ("id", "booking", "created_at")
    search_fields = ("booking__id", "booking__car__plate_number")
    inlines = [MessageInline]


@admin.register(Message)
class MessageAdmin(admin.ModelAdmin):
    list_display = ("id", "room", "sender", "is_read", "created_at")
    list_filter = ("is_read",)
    search_fields = ("text", "sender__phone")
