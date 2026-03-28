"""users 应用路由。"""
from django.urls import path
from rest_framework.routers import DefaultRouter

from .views import LoginView, UserViewSet

# trailing_slash=False 使路由为 /api/user 而非 /api/user/
router = DefaultRouter(trailing_slash=False)
router.register(r"user", UserViewSet, basename="user")

urlpatterns = [
	# 统一登录管理路由
	path("login", LoginView.as_view(), name="login"),
]
urlpatterns += router.urls
