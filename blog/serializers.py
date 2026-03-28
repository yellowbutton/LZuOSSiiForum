"""博客模块序列化器。"""
from django.contrib.auth.models import User
from django.db.models import Count, Q
from django.db.models.expressions import RawSQL
from rest_framework import serializers

from .models import Category, Comment, Post, Tag


class AuthorLiteSerializer(serializers.ModelSerializer):
    """用于输出作者简要信息。"""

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


class CategorySerializer(serializers.ModelSerializer):
    """分类序列化器。"""

    class Meta:
        model = Category
        fields = ["id", "name", "slug", "created_at", "updated_at"]
        read_only_fields = ["id", "slug", "created_at", "updated_at"]


class TagSerializer(serializers.ModelSerializer):
    """标签序列化器。"""

    class Meta:
        model = Tag
        fields = ["id", "name", "slug", "created_at", "updated_at"]
        read_only_fields = ["id", "slug", "created_at", "updated_at"]


class PostSerializer(serializers.ModelSerializer):
    """文章序列化器。"""

    author = AuthorLiteSerializer(read_only=True)
    category_name = serializers.CharField(source="category.name", read_only=True)
    tags_detail = TagSerializer(source="tags", many=True, read_only=True)
    tag_ids = serializers.PrimaryKeyRelatedField(
        source="tags", queryset=Tag.objects.all(), many=True, write_only=True, required=False
    )

    class Meta:
        model = Post
        fields = [
            "id",
            "title",
            "slug",
            "content",
            "status",
            "author",
            "category",
            "category_name",
            "tags_detail",
            "tag_ids",
            "published_at",
            "view_count",
            "agree_count",
            "hot_score",
            "last_interacted_at",
            "created_at",
            "updated_at",
        ]
        read_only_fields = [
            "id",
            "slug",
            "author",
            "published_at",
            "view_count",
            "agree_count",
            "hot_score",
            "last_interacted_at",
            "created_at",
            "updated_at",
            "category_name",
            "tags_detail",
        ]


class CommentSerializer(serializers.ModelSerializer):
    """评论序列化器。"""

    author = AuthorLiteSerializer(read_only=True)
    reply_count = serializers.IntegerField(read_only=True)

    class Meta:
        model = Comment
        fields = [
            "id",
            "post",
            "author",
            "content",
            "status",
            "is_public",
            "like_count",
            "reply_count",
            "hot_score",
            "last_interacted_at",
            "parent",
            "created_at",
            "updated_at",
        ]
        read_only_fields = [
            "id",
            "author",
            "like_count",
            "reply_count",
            "hot_score",
            "last_interacted_at",
            "created_at",
            "updated_at",
        ]

    def validate(self, attrs):
        """确保回复评论与当前文章一致，避免跨文章挂载。"""
        post = attrs.get("post") or getattr(self.instance, "post", None)
        parent = attrs.get("parent", getattr(self.instance, "parent", None))
        request = self.context.get("request")
        user = getattr(request, "user", None)
        is_admin = bool(user and user.is_authenticated and user.is_staff)

        # 普通用户创建评论时只能创建公开评论。
        if self.instance is None and not is_admin and attrs.get("is_public", True) is False:
            raise serializers.ValidationError({"is_public": "普通用户创建评论时 is_public 必须为 true。"})

        # 普通用户不能把评论从非公开改为公开。
        if (
            self.instance is not None
            and not is_admin
            and self.instance.is_public is False
            and attrs.get("is_public") is True
        ):
            raise serializers.ValidationError({"is_public": "普通用户不能将评论从 false 修改为 true。"})

        if parent is not None and post is not None and parent.post_id != post.id:
            raise serializers.ValidationError({"parent": "父评论必须属于同一篇文章。"})
        if self.instance is not None and parent is not None:
            if parent.id == self.instance.id:
                raise serializers.ValidationError({"parent": "父评论不能是自己。"})

            # 防止形成环：不能把父评论设置为自己的任意后代。
            ancestor = parent
            while ancestor is not None:
                if ancestor.id == self.instance.id:
                    raise serializers.ValidationError({"parent": "父评论不能是自己的子孙评论。"})
                ancestor = ancestor.parent

        return attrs


class CommentTreeSerializer(CommentSerializer):
    """树形评论序列化器：返回当前评论及其递归子回复。"""

    replies = serializers.SerializerMethodField()

    class Meta(CommentSerializer.Meta):
        fields = CommentSerializer.Meta.fields + ["replies"]

    def get_replies(self, obj):
        request = self.context.get("request")
        sort = self.context.get("sort", "latest_interaction")
        is_superuser = bool(request and request.user.is_authenticated and request.user.is_superuser)
        user = request.user if request and request.user.is_authenticated else None

        queryset = obj.replies.select_related("post", "author", "parent").all()
        if is_superuser:
            queryset = queryset.annotate(reply_count=Count("replies", distinct=True))
        elif user is not None:
            queryset = queryset.filter(
                (Q(status=Comment.Status.PUBLISHED) & Q(is_public=True)) | Q(author=user)
            ).distinct()
            queryset = queryset.annotate(
                reply_count=Count(
                    "replies",
                    filter=(Q(replies__status=Comment.Status.PUBLISHED) & Q(replies__is_public=True))
                    | Q(replies__author=user),
                    distinct=True,
                )
            )
        else:
            queryset = queryset.filter(status=Comment.Status.PUBLISHED, is_public=True)
            queryset = queryset.annotate(
                reply_count=Count(
                    "replies",
                    filter=Q(replies__status=Comment.Status.PUBLISHED, replies__is_public=True),
                    distinct=True,
                )
            )

        queryset = self._apply_comment_sort(queryset, sort)
        return CommentTreeSerializer(queryset, many=True, context=self.context).data

    def _apply_comment_sort(self, queryset, sort: str):
        if sort == "most_liked":
            return queryset.order_by("-like_count", "-id")
        if sort == "latest_published":
            return queryset.order_by("-created_at", "-id")
        if sort == "hot":
            return queryset.annotate(
                dynamic_hot=RawSQL(
                    "blog_comment.hot_score / (1 + ((julianday('now') - julianday(blog_comment.last_interacted_at)) * 24.0) / 12.0)",
                    [],
                )
            ).order_by("-dynamic_hot", "-last_interacted_at", "-id")

        return queryset.order_by("-last_interacted_at", "-id")
