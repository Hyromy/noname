from django.contrib import admin

from .models import (
    Activity,
    ActivityHistory,
    ActivityResponse,
    ActivityType,
    Board,
    Col,
    Sprint,
)


@admin.register(ActivityType)
class ActivityTypeAdmin(admin.ModelAdmin):
    list_display = ("name", "color", "icon")
    search_fields = ("name",)


@admin.register(Board)
class BoardAdmin(admin.ModelAdmin):
    list_display = ("keycode", "title", "project", "last_number")
    search_fields = ("keycode", "title", "project__name")
    list_select_related = ("project",)
    readonly_fields = ("last_number",)
    autocomplete_fields = ("project",)


class _ColInline(admin.TabularInline):
    model = Col
    extra = 0
    ordering = ("position",)


@admin.register(Sprint)
class SprintAdmin(admin.ModelAdmin):
    list_display = (
        "title",
        "board",
        "estimated_start_at",
        "estimated_finish_at",
        "open_at",
        "close_at",
    )
    list_filter = ("board",)
    search_fields = ("title", "board__title", "board__keycode")
    list_select_related = ("board",)
    autocomplete_fields = ("board", "collaborators")
    inlines = (_ColInline,)


@admin.register(Col)
class ColAdmin(admin.ModelAdmin):
    list_display = ("name", "sprint", "type", "position", "activity_limit")
    list_filter = ("type",)
    search_fields = ("name", "sprint__title")
    list_select_related = ("sprint",)
    autocomplete_fields = ("sprint",)


class _ActivityResponseInline(admin.TabularInline):
    model = ActivityResponse
    extra = 0
    autocomplete_fields = ("user",)
    readonly_fields = ("created_at", "updated_at")


class _ActivityHistoryInline(admin.TabularInline):
    model = ActivityHistory
    extra = 0
    can_delete = False
    readonly_fields = ("col", "user", "moved_at")

    def has_add_permission(self, request, obj=None):
        return False


@admin.register(Activity)
class ActivityAdmin(admin.ModelAdmin):
    list_display = (
        "__str__",
        "title",
        "col",
        "user_assignee",
        "activity_type",
        "estimated_hours",
        "real_hours",
        "is_internal",
    )
    list_filter = ("sprint__board", "activity_type", "col__type", "is_internal")
    search_fields = ("title", "description", "sprint__board__keycode")
    list_select_related = (
        "sprint__board",
        "col",
        "activity_type",
        "user_assignee",
    )
    readonly_fields = ("number", "created_at", "updated_at")
    autocomplete_fields = (
        "sprint",
        "col",
        "activity_type",
        "user_assignee",
        "user_creator",
        "user_reviewer",
    )
    inlines = (_ActivityResponseInline, _ActivityHistoryInline)

    def save_model(self, request, obj, form, change):
        super().save_model(request, obj, form, change)
        if not change or "col" in form.changed_data:
            ActivityHistory.objects.create(
                activity=obj,
                col=obj.col,
                user=request.user,
            )
