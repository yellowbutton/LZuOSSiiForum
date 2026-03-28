"""博客模块后台管理配置。"""
from django.contrib import admin

from .models import Category, Comment, CommentLike, Post, PostAgree, Tag


@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    list_display = ("id", "name", "slug", "created_at")
    search_fields = ("name", "slug")


@admin.register(Tag)
class TagAdmin(admin.ModelAdmin):
    list_display = ("id", "name", "slug", "created_at")
    search_fields = ("name", "slug")


@admin.register(Post)
class PostAdmin(admin.ModelAdmin):
    list_display = (
        "id",
        "title",
        "status",
        "author",
        "category",
        "published_at",
        "view_count",
        "agree_count",
        "hot_score",
        "last_interacted_at",
        "created_at",
    )
    list_filter = ("status", "category", "created_at")
    search_fields = ("title", "slug", "content")
    autocomplete_fields = ("author", "category", "tags")


@admin.register(Comment)
class CommentAdmin(admin.ModelAdmin):
    list_display = (
        "id",
        "post",
        "author",
        "parent",
        "is_public",
        "like_count",
        "hot_score",
        "last_interacted_at",
        "created_at",
    )
    list_filter = ("is_public", "created_at")
    search_fields = ("content", "author__username", "post__title")
    autocomplete_fields = ("post", "author", "parent")


@admin.register(PostAgree)
class PostAgreeAdmin(admin.ModelAdmin):
    list_display = ("id", "post", "user", "created_at")
    search_fields = ("post__title", "user__username")
    autocomplete_fields = ("post", "user")


@admin.register(CommentLike)
class CommentLikeAdmin(admin.ModelAdmin):
    list_display = ("id", "comment", "user", "created_at")
    search_fields = ("comment__content", "user__username")
    autocomplete_fields = ("comment", "user")
