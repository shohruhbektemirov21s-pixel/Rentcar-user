"""Payments admin — pul/holat maydonlari faqat o'qish uchun.

To'lov holati faqat service-qatlam (saga + idempotent event) orqali o'zgaradi;
admin paneldan qo'lda o'zgartirish saga invariantlarini buzadi. Shu sababli
Payment/PaymentEvent'da add/delete o'chirilgan, pul maydonlari readonly.
Payout `mark-paid` oqimi API'dagi `POST /api/payouts/{id}/mark-paid`
(services.mark_payout_paid) orqali bajariladi.
"""
from django.contrib import admin

from .models import Payment, PaymentEvent, Payout


class PaymentEventInline(admin.TabularInline):
    model = PaymentEvent
    extra = 0
    readonly_fields = (
        "kind", "status", "idempotency_key", "amount", "transaction_id", "raw", "created_at"
    )
    can_delete = False

    def has_add_permission(self, request, obj=None):
        return False


@admin.register(Payment)
class PaymentAdmin(admin.ModelAdmin):
    list_display = ("booking", "provider", "deposit_status", "deposit_amount", "rent_status")
    list_filter = ("provider", "deposit_status", "rent_status")
    # Pul va holat maydonlari faqat service-qatlam orqali o'zgaradi.
    readonly_fields = (
        "booking",
        "provider",
        "rent_amount",
        "deposit_amount",
        "deposit_captured",
        "deposit_status",
        "rent_status",
        "hold_txn_id",
        "capture_txn_id",
    )
    inlines = [PaymentEventInline]

    def has_add_permission(self, request):
        return False

    def has_delete_permission(self, request, obj=None):
        return False


@admin.register(Payout)
class PayoutAdmin(admin.ModelAdmin):
    """Owner payoutlari (M7.3) — admin `mark-paid`ni API orqali bajaradi, bu yerda kuzatadi."""

    list_display = ("booking", "owner", "gross_amount", "net_amount", "status", "paid_at")
    list_filter = ("status",)
    search_fields = ("booking__id", "owner__phone")
    autocomplete_fields = ("paid_by",)
    # Summa va bog'lanishlar service-qatlamda hisoblanadi — adminda o'zgarmaydi.
    readonly_fields = (
        "booking", "owner", "gross_amount", "commission_amount", "net_amount", "created_at"
    )

    def has_add_permission(self, request):
        return False

    def has_delete_permission(self, request, obj=None):
        return False


@admin.register(PaymentEvent)
class PaymentEventAdmin(admin.ModelAdmin):
    """PENDING (muzlab qolgan) saga yozuvlarini kuzatish uchun (A2)."""

    list_display = ("payment", "kind", "status", "amount", "idempotency_key", "created_at")
    list_filter = ("status", "kind")
    search_fields = ("idempotency_key", "transaction_id")
    readonly_fields = (
        "payment", "kind", "status", "idempotency_key", "amount", "transaction_id", "raw"
    )

    def has_add_permission(self, request):
        return False

    def has_delete_permission(self, request, obj=None):
        return False
