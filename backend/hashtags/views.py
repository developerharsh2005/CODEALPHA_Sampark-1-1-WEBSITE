from django.shortcuts import get_object_or_404
from rest_framework.decorators import api_view
from rest_framework.response import Response

from backend.config.api import cursor_page, post_dict, sanitize_text
from .models import Hashtag


@api_view(["GET"])
def hashtag_posts(request, tag):
    name = sanitize_text(tag, 50).lower().lstrip("#")
    hashtag = get_object_or_404(Hashtag, name=name)
    qs = hashtag.posts.select_related("author").prefetch_related("hashtags")
    posts, page = cursor_page(qs, request, limit=10, order="-created_at")
    return Response({"hashtag": hashtag.name, "posts": [post_dict(post, request.user) for post in posts], **page})
