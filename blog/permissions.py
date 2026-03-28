"""博客模块权限控制。"""
from rest_framework.permissions import SAFE_METHODS, BasePermission


class IsAuthorOrSuperuserOrReadOnly(BasePermission):
    """
    对象级权限：
    - 读请求允许所有人
    - 写请求仅作者本人或超级管理员可操作
    """

    def has_object_permission(self, request, view, obj):
        if request.method in SAFE_METHODS:
            return True

        owner = None
        if hasattr(obj, "author"):
            owner = obj.author

        return bool(request.user and request.user.is_authenticated and (request.user.is_superuser or owner == request.user))
