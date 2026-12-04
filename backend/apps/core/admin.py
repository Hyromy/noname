from django.contrib import admin

from .models import (
    CollaboratorWork,
    Project,
    ProjectCategory,
    ProjectResource,
    ProjectStatus,
    WorkRoleType,
)


@admin.register(ProjectStatus)
class ProjectStatusAdmin(admin.ModelAdmin):
    list_display = ("name", "description")
    search_fields = ("name",)


@admin.register(ProjectCategory)
class ProjectCategoryAdmin(admin.ModelAdmin):
    list_display = ("name", "description")
    search_fields = ("name",)


@admin.register(WorkRoleType)
class WorkRoleTypeAdmin(admin.ModelAdmin):
    list_display = ("name", "description")
    search_fields = ("name",)


class _ProjectResourceInline(admin.TabularInline):
    model = ProjectResource
    extra = 0


class _CollaboratorWorkInline(admin.TabularInline):
    model = CollaboratorWork
    extra = 0
    autocomplete_fields = ("user", "work_role_type", "currency")


@admin.register(Project)
class ProjectAdmin(admin.ModelAdmin):
    list_display = ("name", "status", "budget", "currency", "created_at")
    list_filter = ("status", "categories", "currency")
    search_fields = ("name", "description", "clients__username")
    list_select_related = ("status", "currency")
    date_hierarchy = "created_at"
    readonly_fields = ("created_at",)
    filter_horizontal = ("clients", "categories")
    inlines = (_ProjectResourceInline, _CollaboratorWorkInline)


@admin.register(ProjectResource)
class ProjectResourceAdmin(admin.ModelAdmin):
    list_display = ("name", "type", "project", "provider", "expires_at")
    list_filter = ("type", "provider")
    search_fields = ("name", "provider", "project__name")
    list_select_related = ("project",)
    raw_id_fields = ("project",)


@admin.register(CollaboratorWork)
class CollaboratorWorkAdmin(admin.ModelAdmin):
    list_display = (
        "project",
        "user",
        "work_role_type",
        "agreed_payment",
        "currency",
    )
    list_filter = ("work_role_type", "currency")
    search_fields = ("project__name", "user__username")
    list_select_related = ("project", "user", "work_role_type", "currency")
    raw_id_fields = ("project",)
    autocomplete_fields = ("user", "work_role_type", "currency")
