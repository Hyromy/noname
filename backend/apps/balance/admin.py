from django.contrib import admin

from .models import (
    CollaboratorPayment,
    ConceptType,
    PaymentMethod,
    RecurringCharge,
    Ticket,
    TicketConcept,
    TicketPayment,
)


class _TicketConceptInline(admin.TabularInline):
    model = TicketConcept
    extra = 0


class _TicketPaymentInline(admin.TabularInline):
    model = TicketPayment
    extra = 0


@admin.register(ConceptType)
class ConceptTypeAdmin(admin.ModelAdmin):
    list_display = ("name",)
    search_fields = ("name",)


@admin.register(PaymentMethod)
class PaymentMethodAdmin(admin.ModelAdmin):
    list_display = ("name",)
    search_fields = ("name",)


@admin.register(RecurringCharge)
class RecurringChargeAdmin(admin.ModelAdmin):
    list_display = (
        "concept",
        "client",
        "project",
        "amount",
        "currency",
        "interval",
        "next_due_at",
        "is_active",
    )
    list_filter = ("is_active", "interval", "currency", "concept_type")
    search_fields = ("concept", "client__username")
    list_select_related = ("client", "project", "currency")
    raw_id_fields = ("project",)
    autocomplete_fields = ("client",)


@admin.register(Ticket)
class TicketAdmin(admin.ModelAdmin):
    list_display = (
        "id",
        "client",
        "project",
        "total",
        "paid_amount",
        "pending_balance",
        "currency",
        "due_at",
    )
    readonly_fields = ("created_at", "total", "paid_amount", "pending_balance")
    list_filter = ("currency", "due_at")
    search_fields = ("id", "client__username")
    list_select_related = ("client", "project", "currency")
    date_hierarchy = "created_at"
    raw_id_fields = ("project",)
    autocomplete_fields = ("client",)
    inlines = (_TicketConceptInline, _TicketPaymentInline)


@admin.register(TicketConcept)
class TicketConceptAdmin(admin.ModelAdmin):
    list_display = (
        "concept",
        "ticket",
        "concept_type",
        "subtotal",
        "recurring_charge",
        "period_start",
    )
    list_filter = ("concept_type",)
    search_fields = ("concept",)
    list_select_related = ("ticket", "concept_type", "recurring_charge")
    raw_id_fields = ("ticket", "recurring_charge")


@admin.register(TicketPayment)
class TicketPaymentAdmin(admin.ModelAdmin):
    list_display = ("ticket", "amount", "payment_method", "paid_at", "reference")
    list_filter = ("payment_method",)
    search_fields = ("reference", "concept")
    list_select_related = ("ticket", "payment_method")
    date_hierarchy = "paid_at"
    raw_id_fields = ("ticket",)


@admin.register(CollaboratorPayment)
class CollaboratorPaymentAdmin(admin.ModelAdmin):
    list_display = (
        "collaborator_work",
        "amount",
        "payment_method",
        "paid_at",
        "reference",
    )
    list_filter = ("payment_method",)
    search_fields = ("reference", "concept")
    list_select_related = ("collaborator_work", "payment_method")
    date_hierarchy = "paid_at"
    raw_id_fields = ("collaborator_work",)
