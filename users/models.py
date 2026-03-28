"""users 应用模型。"""
from django.contrib.auth.models import User
from django.db import models


class UserProfile(models.Model):
    """用户扩展信息。"""

    class Level(models.IntegerChoices):
        LV1 = 1, "Lv1"
        LV2 = 2, "Lv2"
        LV3 = 3, "Lv3"
        LV4 = 4, "Lv4"
        LV5 = 5, "Lv5"

    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name="profile", verbose_name="用户")
    level = models.PositiveSmallIntegerField(choices=Level.choices, default=Level.LV1, verbose_name="等级")

    class Meta:
        verbose_name = "用户资料"
        verbose_name_plural = "用户资料"

    def __str__(self) -> str:
        return f"{self.user.username} - {self.get_level_display()}"
