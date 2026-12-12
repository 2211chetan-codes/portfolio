from django.contrib import admin
from django.utils.html import format_html
from urllib.parse import quote

from .models import Experience, Message, Profile, Project, Tool

admin.site.site_header = "Chetan Balpande / Portfolio"
admin.site.site_title = "Portfolio"
admin.site.index_title = "Manage your site"


@admin.register(Profile)
class ProfileAdmin(admin.ModelAdmin):
    def has_add_permission(self, request):
        return False

    def has_delete_permission(self, request, obj=None):
        return False


@admin.register(Project)
class ProjectAdmin(admin.ModelAdmin):
    list_display = ("title", "category", "technologies", "position", "published")
    list_filter = ("category", "published")
    list_editable = ("position", "published")
    search_fields = ("title", "summary", "technologies")


@admin.register(Tool)
class ToolAdmin(admin.ModelAdmin):
    list_display = ("name", "category", "position", "published")
    list_editable = ("position", "published")
    list_filter = ("category", "published")
    search_fields = ("name", "description")


@admin.register(Experience)
class ExperienceAdmin(admin.ModelAdmin):
    list_display = ("organization", "category", "position", "published")
    list_editable = ("position", "published")


@admin.register(Message)
class MessageAdmin(admin.ModelAdmin):
    list_display = ("name", "email", "received", "read")
    list_filter = ("read", "received")
    list_editable = ("read",)
    search_fields = ("name", "email", "message")
    readonly_fields = ("name", "email", "received", "message", "reply")
    fields = (*readonly_fields, "read")
    actions = ["mark_read"]

    def has_add_permission(self, request):
        return False

    @admin.action(description="Mark selected messages as read")
    def mark_read(self, request, queryset):
        queryset.update(read=True)

    @admin.display(description="Reply")
    def reply(self, obj):
        return format_html('<a href="mailto:{}">Open email app</a>', quote(obj.email, safe="@"))
