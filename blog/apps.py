from django.apps import AppConfig


class BlogConfig(AppConfig):
    """博客应用配置。"""

    default_auto_field = "django.db.models.BigAutoField"
    name = "blog"
