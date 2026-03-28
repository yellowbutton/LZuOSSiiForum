"""用户 API 视图。"""
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.models import User
from rest_framework import status, viewsets
from rest_framework.exceptions import PermissionDenied
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from .serializers import UserSerializer


class UserViewSet(viewsets.ModelViewSet):
    """
    最简用户管理 ViewSet。

    自动提供以下接口：
    - GET    /api/user           用户列表
    - POST   /api/user           创建用户
    - GET    /api/user/{id}      用户详情
    - PUT    /api/user/{id}      整体更新
    - PATCH  /api/user/{id}      局部更新
    - DELETE /api/user/{id}      删除用户
    """

    queryset = User.objects.all().order_by("id")
    serializer_class = UserSerializer

    def get_permissions(self):
        """
        权限规则：
        - 注册（create）允许匿名访问
        - 其余用户接口必须登录
        """
        if self.action == "create":
            return [AllowAny()]
        return [IsAuthenticated()]

    def list(self, request, *args, **kwargs):
        """仅超级管理员可以查询用户列表。"""
        if not request.user.is_superuser:
            raise PermissionDenied("只有超级管理员可以查询用户列表。")
        return super().list(request, *args, **kwargs)

    def get_queryset(self):
        """
        查询范围控制：
        - 超级管理员可查看所有用户
        - 普通用户仅可查看自己
        """
        user = self.request.user
        if user.is_authenticated and user.is_superuser:
            return User.objects.all().order_by("id")
        if user.is_authenticated:
            return User.objects.filter(id=user.id)
        return User.objects.none()


class LoginView(APIView):
    """
    登录管理接口（统一路由：/api/login）。

    - POST   /api/login  登录
    - GET    /api/login  保持登录状态检查
    - DELETE /api/login  退出登录
    """

    def get_permissions(self):
        # 登录允许匿名；状态检查与退出登录要求已登录
        if self.request.method == "POST":
            return [AllowAny()]
        return [IsAuthenticated()]

    def post(self, request):
        """用户登录：校验用户名密码并写入会话。"""
        username = request.data.get("username")
        password = request.data.get("password")

        if not username or not password:
            return Response(
                {"detail": "username 和 password 都是必填项。"},
                status=status.HTTP_400_BAD_REQUEST,
            )

        user = authenticate(request, username=username, password=password)
        if user is None:
            return Response(
                {"detail": "用户名或密码错误。"},
                status=status.HTTP_400_BAD_REQUEST,
            )

        login(request, user)
        return Response(
            {
                "detail": "登录成功。",
                "id": user.id,
                "username": user.username,
            },
            status=status.HTTP_200_OK,
        )

    def get(self, request):
        """检查当前会话是否保持登录。"""
        return Response(
            {
                "authenticated": True,
                "id": request.user.id,
                "username": request.user.username,
            },
            status=status.HTTP_200_OK,
        )

    def delete(self, request):
        """退出登录：清理当前会话。"""
        logout(request)
        return Response({"detail": "已退出登录。"}, status=status.HTTP_200_OK)
