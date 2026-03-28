"""博客模块分页配置。"""
from rest_framework.pagination import PageNumberPagination


class StandardResultsSetPagination(PageNumberPagination):
    """统一分页：默认 10 条，支持自定义 page_size。"""

    page_size = 10
    page_size_query_param = "page_size"
    max_page_size = 50


class PostSearchPagination(StandardResultsSetPagination):
    """搜索结果中的文章分页。"""

    page_query_param = "post_page"
    page_size_query_param = "post_page_size"


class CommentSearchPagination(StandardResultsSetPagination):
    """搜索结果中的评论分页。"""

    page_query_param = "comment_page"
    page_size_query_param = "comment_page_size"
