"""博客系统数据模型。"""
from django.contrib.auth.models import User
from django.core.exceptions import ValidationError
from django.db import IntegrityError
from django.db import models
from django.db.models import F
from django.db.models.signals import pre_delete
from django.dispatch import receiver
from django.utils.text import slugify
from django.utils import timezone


class TimeStampedModel(models.Model):
    """抽象时间基类：统一维护创建和更新时间。"""

    created_at = models.DateTimeField(auto_now_add=True, verbose_name="创建时间")
    updated_at = models.DateTimeField(auto_now=True, verbose_name="更新时间")

    class Meta:
        abstract = True


def _build_unique_slug(instance, source_value: str, field_name: str, max_length: int) -> str:
    """根据指定字段值生成唯一 slug，避免前端/调用方手工维护。"""
    base = slugify(source_value, allow_unicode=True) or instance.__class__.__name__.lower()
    model_cls = instance.__class__
    queryset = model_cls.objects.all()
    if instance.pk:
        queryset = queryset.exclude(pk=instance.pk)

    suffix = 1
    while True:
        candidate = base
        if suffix > 1:
            suffix_text = f"-{suffix}"
            candidate = f"{base[: max_length - len(suffix_text)]}{suffix_text}"
        candidate = candidate[:max_length]

        if not queryset.filter(**{field_name: candidate}).exists():
            return candidate
        suffix += 1


class Category(TimeStampedModel):
    """文章分类。"""

    name = models.CharField(max_length=50, unique=True, verbose_name="分类名")
    slug = models.SlugField(max_length=80, unique=True, blank=True, verbose_name="分类标识")

    class Meta:
        verbose_name = "分类"
        verbose_name_plural = "分类"
        ordering = ["name"]

    def __str__(self) -> str:
        return self.name

    def save(self, *args, **kwargs):
        for _ in range(3):
            if not self.slug:
                self.slug = _build_unique_slug(self, self.name, "slug", 80)
            try:
                super().save(*args, **kwargs)
                return
            except IntegrityError as exc:
                if "slug" not in str(exc).lower():
                    raise
                # 并发下唯一键冲突时重新生成 slug 后重试。
                self.slug = ""
        raise IntegrityError("无法为 Category 生成唯一 slug，请重试。")

    def delete(self, *args, **kwargs):
        if self.slug == DEFAULT_CATEGORY_SLUG:
            raise ValidationError("默认分区不可删除。")
        return super().delete(*args, **kwargs)


DEFAULT_CATEGORY_NAME = "默认分区"
DEFAULT_CATEGORY_SLUG = "default-category"


def get_default_category():
    """获取或创建默认分区，确保文章始终有归属分区。"""
    category, _ = Category.objects.get_or_create(
        slug=DEFAULT_CATEGORY_SLUG,
        defaults={"name": DEFAULT_CATEGORY_NAME},
    )
    return category


def get_default_category_id():
    """用于外键默认值/删除回填，返回默认分区主键。"""
    return get_default_category().pk


@receiver(pre_delete, sender=Category)
def protect_default_category_delete(sender, instance, **kwargs):
    """阻止默认分区被删除（包含 QuerySet.delete 场景）。"""
    if instance.slug == DEFAULT_CATEGORY_SLUG:
        raise ValidationError("默认分区不可删除。")


class Tag(TimeStampedModel):
    """文章标签。"""

    name = models.CharField(max_length=30, unique=True, verbose_name="标签名")
    slug = models.SlugField(max_length=60, unique=True, blank=True, verbose_name="标签标识")

    class Meta:
        verbose_name = "标签"
        verbose_name_plural = "标签"
        ordering = ["name"]

    def __str__(self) -> str:
        return self.name

    def save(self, *args, **kwargs):
        for _ in range(3):
            if not self.slug:
                self.slug = _build_unique_slug(self, self.name, "slug", 60)
            try:
                super().save(*args, **kwargs)
                return
            except IntegrityError as exc:
                if "slug" not in str(exc).lower():
                    raise
                # 并发下唯一键冲突时重新生成 slug 后重试。
                self.slug = ""
        raise IntegrityError("无法为 Tag 生成唯一 slug，请重试。")


class Post(TimeStampedModel):
    """博客文章。"""

    class Status(models.TextChoices):
        DRAFT = "draft", "草稿"
        REVIEWING = "reviewing", "审核中"
        CANTPUB = "cantpub", "限制发布"
        PUBLISHED = "published", "已发布"

    title = models.CharField(max_length=200, verbose_name="标题")
    slug = models.SlugField(max_length=220, unique=True, blank=True, verbose_name="文章标识")
    content = models.TextField(verbose_name="正文")
    status = models.CharField(
        max_length=20,
        choices=Status.choices,
        default=Status.DRAFT,
        verbose_name="发布状态",
    )
    author = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name="blog_posts",
        verbose_name="作者",
    )
    category = models.ForeignKey(
        Category,
        on_delete=models.SET(get_default_category_id),
        default=get_default_category_id,
        related_name="posts",
        verbose_name="分类",
    )
    tags = models.ManyToManyField(Tag, blank=True, related_name="posts", verbose_name="标签")
    published_at = models.DateTimeField(null=True, blank=True, verbose_name="发布时间")
    view_count = models.PositiveIntegerField(default=0, verbose_name="浏览量")
    agree_count = models.PositiveIntegerField(default=0, verbose_name="赞同数")
    hot_score = models.FloatField(default=0.0, verbose_name="热度分")
    last_interacted_at = models.DateTimeField(default=timezone.now, verbose_name="最后互动时间")

    class Meta:
        verbose_name = "文章"
        verbose_name_plural = "文章"
        ordering = ["-created_at"]

    def __str__(self) -> str:
        return self.title

    def save(self, *args, **kwargs):
        # 状态切换为发布时，自动补发布时间。
        if self.status == self.Status.PUBLISHED and self.published_at is None:
            self.published_at = timezone.now()

        for _ in range(3):
            if not self.slug:
                self.slug = _build_unique_slug(self, self.title, "slug", 220)
            try:
                super().save(*args, **kwargs)
                return
            except IntegrityError as exc:
                if "slug" not in str(exc).lower():
                    raise
                # 并发下唯一键冲突时重新生成 slug 后重试。
                self.slug = ""
        raise IntegrityError("无法为 Post 生成唯一 slug，请重试。")

    def bump_interaction(self, hot_delta: float) -> None:
        """互动后更新文章热度和最后互动时间。"""
        Post.objects.filter(pk=self.pk).update(
            hot_score=F("hot_score") + hot_delta,
            last_interacted_at=timezone.now(),
        )


class Comment(TimeStampedModel):
    """文章评论。"""

    class Status(models.TextChoices):
        PENDING = "pending", "审核中"
        PUBLISHED = "published", "已发布"
        REJECTED = "rejected", "已驳回"

    post = models.ForeignKey(
        Post,
        on_delete=models.CASCADE,
        related_name="comments",
        verbose_name="所属文章",
    )
    author = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name="blog_comments",
        verbose_name="评论人",
    )
    content = models.TextField(verbose_name="评论内容")
    status = models.CharField(
        max_length=20,
        choices=Status.choices,
        default=Status.PUBLISHED,
        verbose_name="审核状态",
    )
    is_public = models.BooleanField(default=True, verbose_name="是否公开")
    like_count = models.PositiveIntegerField(default=0, verbose_name="点赞数")
    hot_score = models.FloatField(default=0.0, verbose_name="热度分")
    last_interacted_at = models.DateTimeField(default=timezone.now, verbose_name="最后互动时间")
    parent = models.ForeignKey(
        "self",
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        related_name="replies",
        verbose_name="父评论",
    )

    class Meta:
        verbose_name = "评论"
        verbose_name_plural = "评论"
        ordering = ["-created_at"]

    def __str__(self) -> str:
        return f"{self.author.username}: {self.content[:20]}"

    def bump_interaction(self, hot_delta: float) -> None:
        """互动后更新评论热度和最后互动时间。"""
        Comment.objects.filter(pk=self.pk).update(
            hot_score=F("hot_score") + hot_delta,
            last_interacted_at=timezone.now(),
        )


class PostAgree(TimeStampedModel):
    """文章赞同关系：一个用户对一篇文章只能赞同一次。"""

    post = models.ForeignKey(
        Post,
        on_delete=models.CASCADE,
        related_name="agrees",
        verbose_name="文章",
    )
    user = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name="post_agrees",
        verbose_name="用户",
    )

    class Meta:
        verbose_name = "文章赞同"
        verbose_name_plural = "文章赞同"
        constraints = [
            models.UniqueConstraint(fields=["post", "user"], name="unique_post_user_agree"),
        ]

    def __str__(self) -> str:
        return f"{self.user.username} -> {self.post.title}"


class CommentLike(TimeStampedModel):
    """评论点赞关系：一个用户对一条评论只能点赞一次。"""

    comment = models.ForeignKey(
        Comment,
        on_delete=models.CASCADE,
        related_name="likes",
        verbose_name="评论",
    )
    user = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name="comment_likes",
        verbose_name="用户",
    )

    class Meta:
        verbose_name = "评论点赞"
        verbose_name_plural = "评论点赞"
        constraints = [
            models.UniqueConstraint(fields=["comment", "user"], name="unique_comment_user_like"),
        ]

    def __str__(self) -> str:
        return f"{self.user.username} -> comment:{self.comment_id}"
