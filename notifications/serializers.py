"""通知序列化器。"""
from django.contrib.auth.models import User
from rest_framework import serializers

from .models import Notification


class UserLiteSerializer(serializers.ModelSerializer):
    """轻量用户输出。"""

    level = serializers.SerializerMethodField()

    class Meta:
        model = User
        fields = ["id", "username", "level"]

    def get_level(self, obj):
        profile = getattr(obj, "profile", None)
        if profile:
            return profile.level
        from users.models import UserProfile
        profile, _ = UserProfile.objects.get_or_create(user=obj)
        return profile.level


class NotificationSerializer(serializers.ModelSerializer):
    """通知输出序列化器。"""

    recipient = UserLiteSerializer(read_only=True)
    actor = UserLiteSerializer(read_only=True)

    class Meta:
        model = Notification
        fields = [
            "id",
            "recipient",
            "actor",
            "type",
            "title",
            "content",
            "post_id",
            "comment_id",
            "is_read",
            "created_at",
            "read_at",
        ]
        read_only_fields = fields
