from django.contrib import admin

from .models import Payment, PaymentEvent, Payout


class PaymentEventInline(admin.TabularInline):
    model = PaymentEvent
    extra = 0
    readonly_fields = (
        "kind", "status", "idempotency_key", "amount", "transaction_id", "raw", "created_at"
    )
    can_delete = False


@admin.register(Payment)
class PaymentAdmin(admin.ModelAdmin):
    list_display = ("booking", "provider", "deposit_status", "deposit_amount", "rent_status")
    list_filter = ("provider", "deposit_status", "rent_status")
    readonly_fields = ("hold_txn_id", "capture_txn_id")
    inlines = [PaymentEventInline]


@admin.register(Payout)
class PayoutAdmin(admin.ModelAdmin):
    """Owner payoutlari (M7.3) — admin `mark-paid`ni API yoki shu yerdan kuzatadi."""

    list_display = ("booking", "owner", "gross_amount", "net_amount", "status", "paid_at")
    list_filter = ("status",)
    search_fields = ("booking__id", "owner__phone")
    autocomplete_fields = ("booking", "owner", "paid_by")
    readonly_fields = ("gross_amount", "commission_amount", "net_amount", "created_at")


@admin.register(PaymentEvent)
class PaymentEventAdmin(admin.ModelAdmin):
    """PENDING (muzlab qolgan) saga yozuvlarini kuzatish uchun (A2)."""

    list_display = ("payment", "kind", "status", "amount", "idempotency_key", "created_at")
    list_filter = ("status", "kind")
    search_fields = ("idempotency_key", "transaction_id")
    readonly_fields = (
        "payment", "kind", "status", "idempotency_key", "amount", "transaction_id", "raw"
    )
