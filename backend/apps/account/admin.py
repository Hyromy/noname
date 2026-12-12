from django.contrib import admin

from .models import (
    ContactType,
    UserContact,
)


@admin.register(ContactType)
class ContactTypeAdmin(admin.ModelAdmin):
    list_display = ("name",)
    search_fields = ("name",)


@admin.register(UserContact)
class UserContactAdmin(admin.ModelAdmin):
    list_display = ("user", "contact_type", "value")
    list_filter = ("user", "contact_type")
    search_fields = ("user__username", "value")
