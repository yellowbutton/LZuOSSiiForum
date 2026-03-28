"""项目 URL 路由总入口。"""
from django.contrib import admin
from django.urls import include, path, re_path

from .views import FrontendAppView

urlpatterns = [
    # Django admin 后台
    path("admin/", admin.site.urls),
    # 用户管理 API，目标入口：/api/user
    path("api/", include("users.urls")),
    # 博客系统 API，入口示例：/api/blog/posts
    path("api/", include("blog.urls")),
    # 通知系统 API，入口示例：/api/notifications
    path("api/", include("notifications.urls")),
    # 所有非 API 路由交给前端 SPA
    re_path(r"^(?!api/).*$", FrontendAppView.as_view(), name="frontend-spa"),
]
