"""
Admin 配置。

这里直接复用 Django 内置 User 管理能力，
因此无需额外注册模型，也可以在 /admin/ 管理用户。
"""
from django.contrib import admin

from .models import UserProfile


@admin.register(UserProfile)
class UserProfileAdmin(admin.ModelAdmin):
	list_display = ("id", "user", "level")
	list_filter = ("level",)
	search_fields = ("user__username",)


# Django 内置 User 已在 django.contrib.auth.admin 中注册。
