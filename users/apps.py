from django.apps import AppConfig


class UsersConfig(AppConfig):
    """users 应用配置。"""

    default_auto_field = "django.db.models.BigAutoField"
    name = "users"

    def ready(self):
        from . import signals  # noqa: F401
