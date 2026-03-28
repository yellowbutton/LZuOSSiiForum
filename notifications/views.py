"""通知接口视图。"""
from django.utils import timezone
from rest_framework import status, viewsets
from rest_framework.decorators import action
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response

from blog.pagination import StandardResultsSetPagination

from .models import Notification
from .serializers import NotificationSerializer


class NotificationViewSet(viewsets.ReadOnlyModelViewSet):
    """通知读取与已读操作接口。"""

    serializer_class = NotificationSerializer
    permission_classes = [IsAuthenticated]
    pagination_class = StandardResultsSetPagination

    def get_queryset(self):
        """仅返回当前登录用户的通知。"""
        return Notification.objects.filter(recipient=self.request.user).select_related(
            "recipient", "actor"
        )

    @action(detail=False, methods=["get"], url_path="unread-count")
    def unread_count(self, request):
        """获取未读通知数量。"""
        count = self.get_queryset().filter(is_read=False).count()
        return Response({"unread_count": count})

    @action(detail=True, methods=["post"], url_path="read")
    def mark_read(self, request, pk=None):
        """将单条通知标记为已读。"""
        instance = self.get_object()
        instance.mark_read()
        return Response(self.get_serializer(instance).data)

    @action(detail=False, methods=["post"], url_path="read-all")
    def mark_all_read(self, request):
        """将当前用户全部未读通知标记为已读。"""
        now = timezone.now()
        updated = self.get_queryset().filter(is_read=False).update(is_read=True, read_at=now)
        return Response({"updated": updated}, status=status.HTTP_200_OK)
