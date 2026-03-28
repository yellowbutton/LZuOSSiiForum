"""
Django 项目配置。
这是一个最简用户管理 API 示例：
- 提供 `/api/user` 用户管理接口
- 提供 `/admin/` 管理后台
"""
from pathlib import Path

# 项目根目录
BASE_DIR = Path(__file__).resolve().parent.parent

# 开发环境密钥（示例用途，生产环境请改为环境变量）
SECRET_KEY = "django-insecure-change-me-in-production"

# 开发模式开启调试
DEBUG = True

# 允许访问的主机（开发阶段可先全部放开）
ALLOWED_HOSTS: list[str] = ["*"]

# 安装的应用
INSTALLED_APPS = [
    # Django 内置功能
    "django.contrib.admin",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",
    # 第三方应用：Django REST framework
    "rest_framework",
    # 本地应用：用户管理 API
    "users",
    # 本地应用：博客系统
    "blog",
    # 本地应用：通知系统
    "notifications",
]

# 中间件（请求/响应处理链）
MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
]

ROOT_URLCONF = "config.urls"

# 模板配置（admin 页面需要）
TEMPLATES = [
    {
        "BACKEND": "django.template.backends.django.DjangoTemplates",
        "DIRS": [],
        "APP_DIRS": True,
        "OPTIONS": {
            "context_processors": [
                "django.template.context_processors.request",
                "django.contrib.auth.context_processors.auth",
                "django.contrib.messages.context_processors.messages",
            ],
        },
    },
]

WSGI_APPLICATION = "config.wsgi.application"
ASGI_APPLICATION = "config.asgi.application"

# 最简 SQLite 数据库配置
DATABASES = {
    "default": {
        "ENGINE": "django.db.backends.sqlite3",
        "NAME": BASE_DIR / "db.sqlite3",
    }
}

# 密码校验器（开发演示保留默认）
AUTH_PASSWORD_VALIDATORS = [
    {
        "NAME": "django.contrib.auth.password_validation.UserAttributeSimilarityValidator",
    },
    {
        "NAME": "django.contrib.auth.password_validation.MinimumLengthValidator",
    },
    {
        "NAME": "django.contrib.auth.password_validation.CommonPasswordValidator",
    },
    {
        "NAME": "django.contrib.auth.password_validation.NumericPasswordValidator",
    },
]

# 国际化
LANGUAGE_CODE = "zh-hans"
TIME_ZONE = "Asia/Shanghai"
USE_I18N = True
USE_TZ = True

# 静态资源
STATIC_URL = "/assets/"
STATICFILES_DIRS = [
    BASE_DIR / "frontend" / "dist" / "assets",
]

# 默认主键字段类型
DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"

# DRF 基础配置
REST_FRAMEWORK = {
    # 使用 Session + Basic，便于快速在浏览器和工具中调试
    "DEFAULT_AUTHENTICATION_CLASSES": [
        "rest_framework.authentication.SessionAuthentication",
        "rest_framework.authentication.BasicAuthentication",
    ],
    # 默认要求登录，具体接口可按需放开（如注册、登录）
    "DEFAULT_PERMISSION_CLASSES": [
        "rest_framework.permissions.IsAuthenticated",
    ],
}
