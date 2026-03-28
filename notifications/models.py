"""通知系统数据模型。"""
from django.contrib.auth.models import User
from django.db import models
from django.utils import timezone


class Notification(models.Model):
    """站内通知。"""

    class Type(models.TextChoices):
        POST_AGREE = "post_agree", "文章被赞同"
        COMMENT_REPLY = "comment_reply", "评论被回复"
        POST_COMMENT = "post_comment", "文章收到评论"
        COMMENT_LIKE = "comment_like", "评论被点赞"

    recipient = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name="notifications",
        verbose_name="接收人",
    )
    actor = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name="sent_notifications",
        verbose_name="触发人",
    )
    type = models.CharField(max_length=30, choices=Type.choices, verbose_name="通知类型")
    title = models.CharField(max_length=120, verbose_name="通知标题")
    content = models.CharField(max_length=255, blank=True, verbose_name="通知内容")

    post_id = models.PositiveBigIntegerField(null=True, blank=True, verbose_name="关联文章ID")
    comment_id = models.PositiveBigIntegerField(null=True, blank=True, verbose_name="关联评论ID")

    is_read = models.BooleanField(default=False, verbose_name="是否已读")
    created_at = models.DateTimeField(auto_now_add=True, verbose_name="创建时间")
    read_at = models.DateTimeField(null=True, blank=True, verbose_name="已读时间")

    class Meta:
        verbose_name = "通知"
        verbose_name_plural = "通知"
        ordering = ["-created_at"]

    def __str__(self) -> str:
        return f"{self.recipient.username} <- {self.actor.username}: {self.title}"

    def mark_read(self) -> None:
        """标记当前通知为已读。"""
        if not self.is_read:
            self.is_read = True
            self.read_at = timezone.now()
            self.save(update_fields=["is_read", "read_at"])
