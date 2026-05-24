from django.db.models import Q
from rest_framework.decorators import api_view
from rest_framework.response import Response

from backend.config.api import cursor_page, post_dict, sanitize_text, user_public_dict
from backend.posts.models import Post
from backend.users.models import User


@api_view(["GET"])
def search(request):
    q = sanitize_text(request.GET.get("q"), 80)
    kind = request.GET.get("type", "posts")
    if not q:
        return Response({"users": [], "posts": [], "query": ""})
    if kind == "users":
        users = User.objects.filter(Q(username__icontains=q) | Q(display_name__icontains=q)).order_by("username")[:10]
        return Response({"users": [user_public_dict(user, request.user) for user in users], "query": q})
    posts_qs = Post.objects.filter(content__icontains=q).select_related("author").prefetch_related("hashtags")
    posts, page = cursor_page(posts_qs, request, limit=10, order="-created_at")
    return Response({"posts": [post_dict(post, request.user) for post in posts], "query": q, **page})
