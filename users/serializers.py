"""用户序列化器。"""
from django.contrib.auth.models import User
from rest_framework import serializers

from .models import UserProfile


class UserSerializer(serializers.ModelSerializer):
    """
    用户序列化器。

    功能：
    - 读取用户基础字段
    - 创建/更新时接收 password，并进行哈希保存
    - 避免明文密码出现在响应里（write_only=True）
    """

    # 使用 CharField 以移除邮箱格式校验，仅保留字符串与长度校验。
    email = serializers.CharField(required=False, allow_blank=True, max_length=254)
    password = serializers.CharField(write_only=True, required=False)
    level = serializers.ChoiceField(choices=UserProfile.Level.choices, required=False)

    class Meta:
        model = User
        fields = [
            "id",
            "username",
            "email",
            "level",
            "password",
        ]
        read_only_fields = ["id"]

    def create(self, validated_data):
        """创建用户时用 set_password 进行安全哈希。"""
        level = validated_data.pop("level", UserProfile.Level.LV1)
        password = validated_data.pop("password", None)
        user = User(**validated_data)
        if password:
            user.set_password(password)
        else:
            # 必须提供密码
            raise serializers.ValidationError({"password": "This field is required."})
        user.save()
        UserProfile.objects.update_or_create(user=user, defaults={"level": level})
        return user

    def update(self, instance, validated_data):
        """更新用户，并在传入 password 时重置密码哈希。"""
        level = validated_data.pop("level", None)
        password = validated_data.pop("password", None)
        for attr, value in validated_data.items():
            setattr(instance, attr, value)
        if password:
            instance.set_password(password)
        instance.save()
        if level is not None:
            UserProfile.objects.update_or_create(user=instance, defaults={"level": level})
        return instance

    def to_representation(self, instance):
        data = super().to_representation(instance)
        profile, _ = UserProfile.objects.get_or_create(user=instance)
        data["level"] = profile.level
        return data
