"""博客模块 API 视图。"""
from django.db.models import Q
from django.db.models import F
from django.db.models import Count
from django.db.models.expressions import RawSQL
from rest_framework.decorators import action
from rest_framework import mixins, viewsets
from rest_framework.exceptions import PermissionDenied
from rest_framework.views import APIView
from rest_framework.permissions import AllowAny, IsAdminUser, IsAuthenticated, IsAuthenticatedOrReadOnly
from rest_framework.response import Response

from .models import Category, Comment, CommentLike, Post, PostAgree, Tag
from .pagination import CommentSearchPagination, PostSearchPagination, StandardResultsSetPagination
from .permissions import IsAuthorOrSuperuserOrReadOnly
from .serializers import CategorySerializer, CommentSerializer, CommentTreeSerializer, PostSerializer, TagSerializer
from notifications.models import Notification
from notifications.services import create_notification


class CategoryViewSet(viewsets.ModelViewSet):
    """分类管理接口。"""

    queryset = Category.objects.all()
    serializer_class = CategorySerializer

    def get_permissions(self):
        # 分类公开可读；增删改仅管理员可操作。
        if self.action in ["list", "retrieve"]:
            return [AllowAny()]
        return [IsAdminUser()]


class TagViewSet(
    mixins.ListModelMixin,
    mixins.RetrieveModelMixin,
    mixins.CreateModelMixin,
    viewsets.GenericViewSet,
):
    """标签接口：仅保留查询与创建。"""

    queryset = Tag.objects.all()
    serializer_class = TagSerializer
    permission_classes = [IsAuthenticatedOrReadOnly]


class PostViewSet(viewsets.ModelViewSet):
    """文章管理接口。"""

    queryset = Post.objects.select_related("author", "category").prefetch_related("tags")
    serializer_class = PostSerializer
    permission_classes = [IsAuthorOrSuperuserOrReadOnly]
    pagination_class = StandardResultsSetPagination

    def get_permissions(self):
        # 文章读取公开；写操作需要登录并通过对象级权限约束。
        if self.action in ["list", "retrieve"]:
            return [AllowAny()]
        if self.action in ["agree", "cancel_agree"]:
            return [IsAuthenticated()]
        return [IsAuthenticated(), IsAuthorOrSuperuserOrReadOnly()]

    def get_queryset(self):
        queryset = (
            Post.objects.select_related("author", "category")
            .prefetch_related("tags")
            .annotate(comment_count=Count("comments", distinct=True))
            .all()
        )
        user = self.request.user

        author_id = self.request.query_params.get("author")
        category_id = self.request.query_params.get("category")
        tag_id = self.request.query_params.get("tag")
        sort = self.request.query_params.get("sort", "latest_published")

        if author_id:
            queryset = queryset.filter(author_id=author_id)
        if category_id:
            queryset = queryset.filter(category_id=category_id)
        if tag_id:
            queryset = queryset.filter(tags__id=tag_id).distinct()

        # 未登录用户只能看到已发布文章。
        if not user.is_authenticated:
            queryset = queryset.filter(status=Post.Status.PUBLISHED)
            return self._apply_post_sort(queryset, sort)

        # 超级管理员可看到所有文章。
        if user.is_superuser:
            return self._apply_post_sort(queryset, sort)

        # 普通登录用户可看到：所有已发布 + 自己的任意状态文章。
        queryset = queryset.filter(Q(status=Post.Status.PUBLISHED) | Q(author=user)).distinct()
        return self._apply_post_sort(queryset, sort)

    def _apply_post_sort(self, queryset, sort: str):
        """文章排序：发布时间/最新互动/最多点赞/最多浏览/综合热度。"""
        if sort == "latest_interaction":
            return queryset.order_by("-last_interacted_at", "-id")
        if sort == "most_liked":
            return queryset.order_by("-agree_count", "-id")
        if sort == "most_viewed":
            return queryset.order_by("-view_count", "-id")
        if sort == "hot":
            # 热度随时间衰减：按最后互动时间与基础热度计算动态分数。
            return queryset.annotate(
                dynamic_hot=RawSQL(
                    "blog_post.hot_score / (1 + ((julianday('now') - julianday(blog_post.last_interacted_at)) * 24.0) / 12.0)",
                    [],
                )
            ).order_by("-dynamic_hot", "-last_interacted_at", "-id")

        # 默认：最新发布（未发布文章按创建时间回退）。
        return queryset.order_by("-updated_at", "-id")

    def _normalize_post_status_for_non_admin(self, current_status, incoming_status):
        """普通用户状态流转：除草稿场景外一律转为 reviewing。"""
        user = self.request.user
        if user.is_staff:
            return incoming_status if incoming_status is not None else current_status

        # 创建：允许保存草稿；其余状态统一进入审核中。
        if current_status is None:
            if incoming_status in [None, Post.Status.DRAFT]:
                return Post.Status.DRAFT
            return Post.Status.REVIEWING

        # 更新：修改草稿可保持草稿；其余状态变更统一进入审核中。
        if current_status == Post.Status.DRAFT and incoming_status in [None, Post.Status.DRAFT]:
            return Post.Status.DRAFT
        return Post.Status.REVIEWING

    def perform_create(self, serializer):
        """创建文章时自动绑定当前登录用户为作者。"""
        incoming_status = serializer.validated_data.get("status")
        normalized_status = self._normalize_post_status_for_non_admin(None, incoming_status)
        serializer.save(author=self.request.user, hot_score=10.0, status=normalized_status)

    def perform_update(self, serializer):
        """更新文章时按权限约束状态流转。"""
        current_instance = self.get_object()
        incoming_status = serializer.validated_data.get("status", current_instance.status)
        normalized_status = self._normalize_post_status_for_non_admin(current_instance.status, incoming_status)
        serializer.save(status=normalized_status)

    def retrieve(self, request, *args, **kwargs):
        """文章详情访问时累计浏览量。"""
        instance = self.get_object()
        Post.objects.filter(pk=instance.pk).update(view_count=F("view_count") + 1)
        instance.bump_interaction(0.2)
        instance.refresh_from_db()
        serializer = self.get_serializer(instance)
        return Response(serializer.data)

    @action(detail=True, methods=["post"], permission_classes=[IsAuthenticated], url_path="agree")
    def agree(self, request, pk=None):
        """为文章添加赞同（幂等：重复点赞不重复计数）。"""
        post = self.get_object()
        _, created = PostAgree.objects.get_or_create(post=post, user=request.user)
        post.agree_count = PostAgree.objects.filter(post=post).count()
        post.save(update_fields=["agree_count"])
        if created:
            post.bump_interaction(3.0)
            create_notification(
                recipient=post.author,
                actor=request.user,
                type=Notification.Type.POST_AGREE,
                title="你的文章收到新赞同",
                content=f"{request.user.username} 赞同了《{post.title}》",
                post_id=post.id,
            )
        return Response({"agree_count": post.agree_count, "agreed": True})

    @agree.mapping.delete
    def cancel_agree(self, request, pk=None):
        """取消赞同。"""
        post = self.get_object()
        deleted, _ = PostAgree.objects.filter(post=post, user=request.user).delete()
        post.agree_count = PostAgree.objects.filter(post=post).count()
        post.save(update_fields=["agree_count"])
        if deleted:
            post.bump_interaction(-1.0)
        return Response({"agree_count": post.agree_count, "agreed": False})


class CommentViewSet(viewsets.ModelViewSet):
    """评论管理接口。"""

    queryset = Comment.objects.select_related("post", "author", "parent")
    serializer_class = CommentSerializer
    permission_classes = [IsAuthorOrSuperuserOrReadOnly]
    pagination_class = StandardResultsSetPagination

    def get_permissions(self):
        # 评论读取公开；写操作需要登录并通过对象级权限约束。
        if self.action in ["list", "retrieve", "tree"]:
            return [AllowAny()]
        if self.action in ["like", "cancel_like"]:
            return [IsAuthenticated()]
        return [IsAuthenticated(), IsAuthorOrSuperuserOrReadOnly()]

    def get_queryset(self):
        queryset = Comment.objects.select_related("post", "author", "parent").all()
        post_id = self.request.query_params.get("post")
        parent_id = self.request.query_params.get("parent")
        author_id = self.request.query_params.get("author")
        category_id = self.request.query_params.get("category")
        tag_id = self.request.query_params.get("tag")
        sort = self.request.query_params.get("sort", "latest_interaction")

        if post_id:
            queryset = queryset.filter(post_id=post_id)

        if author_id:
            queryset = queryset.filter(author_id=author_id)
        if category_id:
            queryset = queryset.filter(post__category_id=category_id)
        if tag_id:
            queryset = queryset.filter(post__tags__id=tag_id).distinct()

        # 仅列表接口默认返回一级评论；详情/点赞/更新/删除不能被该条件误过滤。
        if self.action == "list":
            if parent_id is None:
                queryset = queryset.filter(parent__isnull=True)
            else:
                queryset = queryset.filter(parent_id=parent_id)
        elif parent_id is not None:
            queryset = queryset.filter(parent_id=parent_id)

        user = self.request.user
        if user.is_authenticated and user.is_superuser:
            queryset = queryset.annotate(reply_count=Count("replies", distinct=True))
            return self._apply_comment_sort(queryset, sort)

        # 非发布评论仅作者本人可见。
        if user.is_authenticated:
            visible_filter = (Q(status=Comment.Status.PUBLISHED) & Q(is_public=True)) | Q(author=user)
            queryset = queryset.filter(visible_filter).distinct()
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
        return self._apply_comment_sort(queryset, sort)

    def _apply_comment_sort(self, queryset, sort: str):
        """评论排序：最新互动/最多点赞/最新发布/综合热度。"""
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

        # 默认：最新互动
        return queryset.order_by("-last_interacted_at", "-id")

    def perform_create(self, serializer):
        """创建评论时自动绑定当前登录用户为评论作者。"""
        status = Comment.Status.PENDING if not self.request.user.is_staff else serializer.validated_data.get(
            "status", Comment.Status.PUBLISHED
        )
        comment = serializer.save(author=self.request.user, hot_score=5.0, status=status)
        comment.post.bump_interaction(2.0)

        # 回复评论时，父评论也增加互动热度。
        if comment.parent_id:
            comment.parent.bump_interaction(1.0)
            create_notification(
                recipient=comment.parent.author,
                actor=self.request.user,
                type=Notification.Type.COMMENT_REPLY,
                title="你的评论收到回复",
                content=f"{self.request.user.username} 回复了你的评论",
                post_id=comment.post_id,
                comment_id=comment.id,
            )

            # 避免同一次回复给同一接收人发送两条通知。
            if comment.post.author_id != comment.parent.author_id:
                create_notification(
                    recipient=comment.post.author,
                    actor=self.request.user,
                    type=Notification.Type.POST_COMMENT,
                    title="你的文章收到新评论",
                    content=f"{self.request.user.username} 评论了《{comment.post.title}》",
                    post_id=comment.post_id,
                    comment_id=comment.id,
                )
        else:
            # 一级评论通知文章作者。
            create_notification(
                recipient=comment.post.author,
                actor=self.request.user,
                type=Notification.Type.POST_COMMENT,
                title="你的文章收到新评论",
                content=f"{self.request.user.username} 评论了《{comment.post.title}》",
                post_id=comment.post_id,
                comment_id=comment.id,
            )

    def perform_update(self, serializer):
        """普通用户修改评论后状态保持 pending。"""
        if self.request.user.is_staff:
            serializer.save()
            return
        serializer.save(status=Comment.Status.PENDING)

    @action(detail=False, methods=["get"], permission_classes=[AllowAny], url_path="tree")
    def tree(self, request):
        """
        树形评论接口：
        - 分页对象是一级评论（parent 为空）
        - 每条一级评论携带按排序规则排列的子回复树
        """
        post_id = request.query_params.get("post")
        if not post_id:
            return Response({"detail": "post 参数必填。"}, status=400)

        sort = request.query_params.get("sort", "latest_interaction")
        queryset = Comment.objects.select_related("post", "author", "parent").filter(
            post_id=post_id,
            parent__isnull=True,
        )

        user = request.user
        if not (user.is_authenticated and user.is_superuser):
            if user.is_authenticated:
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
        else:
            queryset = queryset.annotate(reply_count=Count("replies", distinct=True))

        queryset = self._apply_comment_sort(queryset, sort)
        page = self.paginate_queryset(queryset)
        serializer = CommentTreeSerializer(page, many=True, context={"request": request, "sort": sort})
        return self.get_paginated_response(serializer.data)

    @action(detail=True, methods=["post"], permission_classes=[IsAuthenticated], url_path="like")
    def like(self, request, pk=None):
        """点赞评论（幂等）。"""
        comment = self.get_object()
        _, created = CommentLike.objects.get_or_create(comment=comment, user=request.user)
        comment.like_count = CommentLike.objects.filter(comment=comment).count()
        comment.save(update_fields=["like_count"])
        if created:
            comment.bump_interaction(2.0)
            comment.post.bump_interaction(0.8)
            create_notification(
                recipient=comment.author,
                actor=request.user,
                type=Notification.Type.COMMENT_LIKE,
                title="你的评论收到点赞",
                content=f"{request.user.username} 点赞了你的评论",
                post_id=comment.post_id,
                comment_id=comment.id,
            )
        return Response({"like_count": comment.like_count, "liked": True})

    @like.mapping.delete
    def cancel_like(self, request, pk=None):
        """取消评论点赞。"""
        comment = self.get_object()
        deleted, _ = CommentLike.objects.filter(comment=comment, user=request.user).delete()
        comment.like_count = CommentLike.objects.filter(comment=comment).count()
        comment.save(update_fields=["like_count"])
        if deleted:
            comment.bump_interaction(-0.5)
            comment.post.bump_interaction(-0.2)
        return Response({"like_count": comment.like_count, "liked": False})


class BlogSearchView(APIView):
    """
    博客统一搜索接口。

    支持范围：
    - article: 仅搜索文章标题+正文
    - comment: 仅搜索评论内容
    """

    permission_classes = [AllowAny]

    def get(self, request):
        query = (request.query_params.get("q") or "").strip()
        if not query:
            return Response({"detail": "q 参数必填。"}, status=400)

        scope = request.query_params.get("scope", "article")
        sort = request.query_params.get("sort", "latest_interaction")
        category_id = request.query_params.get("category")
        tag_id = request.query_params.get("tag")
        user = request.user

        if scope not in ["article", "comment"]:
            return Response({"detail": "scope 仅支持 article/comment。"}, status=400)

        post_qs = (
            Post.objects.select_related("author", "category")
            .prefetch_related("tags")
            .annotate(comment_count=Count("comments", distinct=True))
            .all()
        )
        comment_qs = Comment.objects.select_related("post", "author", "parent").all()

        # 可选：按分区或标签限定搜索范围。
        if category_id:
            post_qs = post_qs.filter(category_id=category_id)
            comment_qs = comment_qs.filter(post__category_id=category_id)
        if tag_id:
            post_qs = post_qs.filter(tags__id=tag_id).distinct()
            comment_qs = comment_qs.filter(post__tags__id=tag_id).distinct()

        # 可见性约束保持与既有接口一致。
        if not user.is_authenticated:
            post_qs = post_qs.filter(status=Post.Status.PUBLISHED)
            comment_qs = comment_qs.filter(status=Comment.Status.PUBLISHED, is_public=True)
            comment_qs = comment_qs.annotate(
                reply_count=Count(
                    "replies",
                    filter=Q(replies__status=Comment.Status.PUBLISHED, replies__is_public=True),
                    distinct=True,
                )
            )
        elif not user.is_superuser:
            post_qs = post_qs.filter(Q(status=Post.Status.PUBLISHED) | Q(author=user)).distinct()
            comment_qs = comment_qs.filter(
                (Q(status=Comment.Status.PUBLISHED) & Q(is_public=True)) | Q(author=user)
            ).distinct()
            comment_qs = comment_qs.annotate(
                reply_count=Count(
                    "replies",
                    filter=(Q(replies__status=Comment.Status.PUBLISHED) & Q(replies__is_public=True))
                    | Q(replies__author=user),
                    distinct=True,
                )
            )
        else:
            comment_qs = comment_qs.annotate(reply_count=Count("replies", distinct=True))

        # 搜索范围控制。
        if scope == "article":
            post_qs = post_qs.filter(Q(title__icontains=query) | Q(content__icontains=query)).distinct()
            comment_qs = Comment.objects.none()
        else:
            post_qs = Post.objects.none()
            comment_qs = comment_qs.filter(content__icontains=query)

        post_qs = self._apply_post_sort(post_qs, sort)
        comment_qs = self._apply_comment_sort(comment_qs, sort)

        # 搜索结果采用双分页，避免文章和评论相互挤占分页空间。
        post_paginator = PostSearchPagination()
        post_page = post_paginator.paginate_queryset(post_qs, request, view=self)
        post_data = PostSerializer(post_page, many=True, context={"request": request}).data

        comment_paginator = CommentSearchPagination()
        comment_page = comment_paginator.paginate_queryset(comment_qs, request, view=self)
        comment_data = CommentSerializer(comment_page, many=True, context={"request": request}).data

        return Response(
            {
                "query": query,
                "scope": scope,
                "sort": sort,
                "posts": {
                    "count": post_paginator.page.paginator.count,
                    "next": post_paginator.get_next_link(),
                    "previous": post_paginator.get_previous_link(),
                    "results": post_data,
                },
                "comments": {
                    "count": comment_paginator.page.paginator.count,
                    "next": comment_paginator.get_next_link(),
                    "previous": comment_paginator.get_previous_link(),
                    "results": comment_data,
                },
            }
        )

    def _apply_post_sort(self, queryset, sort: str):
        if sort == "latest_published":
            return queryset.order_by("-updated_at", "-id")
        if sort == "most_liked":
            return queryset.order_by("-agree_count", "-id")
        if sort == "most_viewed":
            return queryset.order_by("-view_count", "-id")
        if sort == "hot":
            return queryset.annotate(
                dynamic_hot=RawSQL(
                    "blog_post.hot_score / (1 + ((julianday('now') - julianday(blog_post.last_interacted_at)) * 24.0) / 12.0)",
                    [],
                )
            ).order_by("-dynamic_hot", "-last_interacted_at", "-id")
        return queryset.order_by("-last_interacted_at", "-id")

    def _apply_comment_sort(self, queryset, sort: str):
        if sort == "latest_published":
            return queryset.order_by("-created_at", "-id")
        if sort == "most_liked":
            return queryset.order_by("-like_count", "-id")
        if sort == "hot":
            return queryset.annotate(
                dynamic_hot=RawSQL(
                    "blog_comment.hot_score / (1 + ((julianday('now') - julianday(blog_comment.last_interacted_at)) * 24.0) / 12.0)",
                    [],
                )
            ).order_by("-dynamic_hot", "-last_interacted_at", "-id")
        return queryset.order_by("-last_interacted_at", "-id")


class ReviewQueueView(APIView):
    """管理员专用审核队列接口。"""

    permission_classes = [IsAdminUser]

    def get(self, request):
        posts = (
            Post.objects.select_related("author", "category")
            .prefetch_related("tags")
            .filter(status=Post.Status.REVIEWING)
            .order_by("-updated_at", "-id")
        )
        comments = (
            Comment.objects.select_related("post", "author", "parent")
            .filter(status=Comment.Status.PENDING)
            .annotate(reply_count=Count("replies", distinct=True))
            .order_by("-updated_at", "-id")
        )

        return Response(
            {
                "posts": PostSerializer(posts, many=True, context={"request": request}).data,
                "comments": CommentSerializer(comments, many=True, context={"request": request}).data,
            }
        )
