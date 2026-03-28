"""博客模块路由。"""
from django.urls import path
from rest_framework.routers import DefaultRouter

from .views import BlogSearchView, CategoryViewSet, CommentViewSet, PostViewSet, ReviewQueueView, TagViewSet

router = DefaultRouter(trailing_slash=False)
router.register(r"blog/categories", CategoryViewSet, basename="blog-category")
router.register(r"blog/tags", TagViewSet, basename="blog-tag")
router.register(r"blog/posts", PostViewSet, basename="blog-post")
router.register(r"blog/comments", CommentViewSet, basename="blog-comment")

urlpatterns = [
	path("blog/search", BlogSearchView.as_view(), name="blog-search"),
	path("blog/review-queue", ReviewQueueView.as_view(), name="blog-review-queue"),
]
urlpatterns += router.urls
