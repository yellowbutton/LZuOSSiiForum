"""通知后台管理。"""
from django.contrib import admin

from .models import Notification


@admin.register(Notification)
class NotificationAdmin(admin.ModelAdmin):
    list_display = (
        "id",
        "recipient",
        "actor",
        "type",
        "title",
        "is_read",
        "created_at",
    )
    list_filter = ("type", "is_read", "created_at")
    search_fields = ("title", "content", "recipient__username", "actor__username")
    autocomplete_fields = ("recipient", "actor")
