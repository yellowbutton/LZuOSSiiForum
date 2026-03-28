"""通知服务：统一创建通知记录。"""
from django.contrib.auth.models import User

from .models import Notification


def create_notification(
    *,
    recipient: User,
    actor: User,
    type: str,
    title: str,
    content: str = "",
    post_id: int | None = None,
    comment_id: int | None = None,
) -> None:
    """创建通知。避免给自己发通知。"""
    if recipient.id == actor.id:
        return

    Notification.objects.create(
        recipient=recipient,
        actor=actor,
        type=type,
        title=title,
        content=content,
        post_id=post_id,
        comment_id=comment_id,
    )
