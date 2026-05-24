from django.core.exceptions import ValidationError
from django.db import IntegrityError
from django.db.models import Q
from django.shortcuts import get_object_or_404
from rest_framework.decorators import api_view, parser_classes
from rest_framework.parsers import FormParser, JSONParser, MultiPartParser
from rest_framework.response import Response

from backend.comments.models import Comment
from backend.config.api import (
    comment_dict,
    cursor_page,
    extract_hashtags,
    post_dict,
    require_user,
    sanitize_text,
    validate_image_upload,
)
from backend.hashtags.models import Hashtag
from backend.notifications.models import Notification
from .models import Like, Post


def _sync_hashtags(post):
    tags = []
    for name in extract_hashtags(post.content):
        tag, _ = Hashtag.objects.get_or_create(name=name)
        tags.append(tag)
    post.hashtags.set(tags)


@api_view(["GET"])
def feed(request):
    auth_error = require_user(request)
    if auth_error:
        return auth_error
    following_ids = request.user.following.values_list("following_id", flat=True)
    qs = Post.objects.filter(Q(author=request.user) | Q(author_id__in=following_ids)).select_related("author").prefetch_related("hashtags")
    posts, page = cursor_page(qs, request, limit=10, order="-created_at")
    return Response({"posts": [post_dict(post, request.user) for post in posts], **page})


@api_view(["GET"])
def explore(request):
    qs = Post.objects.select_related("author").prefetch_related("hashtags")
    tag = sanitize_text(request.GET.get("hashtag", "")).lower().lstrip("#")
    if tag:
        qs = qs.filter(hashtags__name=tag)
    posts, page = cursor_page(qs.distinct(), request, limit=10, order="-created_at")
    return Response({"posts": [post_dict(post, request.user) for post in posts], **page})


@api_view(["POST"])
@parser_classes([MultiPartParser, FormParser, JSONParser])
def posts_collection(request):
    auth_error = require_user(request)
    if auth_error:
        return auth_error
    content = sanitize_text(request.data.get("content"), 500)
    if not content and "image" not in request.FILES:
        return Response({"detail": "Post text or an image is required."}, status=400)
    post = Post(author=request.user, content=content)
    if "image" in request.FILES:
        try:
            post.image = validate_image_upload(request.FILES["image"])
        except ValidationError as exc:
            return Response({"detail": exc.message}, status=400)
    post.save()
    _sync_hashtags(post)
    return Response({"post": post_dict(post, request.user)}, status=201)


@api_view(["GET", "PUT", "DELETE"])
@parser_classes([MultiPartParser, FormParser, JSONParser])
def post_detail(request, post_id):
    post = get_object_or_404(Post.objects.select_related("author").prefetch_related("hashtags"), id=post_id)
    if request.method == "GET":
        return Response({"post": post_dict(post, request.user)})

    auth_error = require_user(request)
    if auth_error:
        return auth_error
    if post.author_id != request.user.id:
        return Response({"detail": "You can only modify your own posts."}, status=403)
    if request.method == "DELETE":
        post.delete()
        return Response({"detail": "Post deleted."})

    if "content" in request.data:
        post.content = sanitize_text(request.data.get("content"), 500)
    if "image" in request.FILES:
        try:
            post.image = validate_image_upload(request.FILES["image"])
        except ValidationError as exc:
            return Response({"detail": exc.message}, status=400)
    if not post.content and not post.image:
        return Response({"detail": "Post text or an image is required."}, status=400)
    post.save()
    _sync_hashtags(post)
    return Response({"post": post_dict(post, request.user)})


@api_view(["POST", "DELETE"])
def like_toggle(request, post_id):
    auth_error = require_user(request)
    if auth_error:
        return auth_error
    post = get_object_or_404(Post, id=post_id)
    if request.method == "POST":
        try:
            like, created = Like.objects.get_or_create(post=post, user=request.user)
        except IntegrityError:
            created = False
        if created and post.author_id != request.user.id:
            Notification.objects.create(recipient=post.author, actor=request.user, type=Notification.LIKE, target_id=post.id)
        return Response({"liked": True, "post": post_dict(post, request.user)})

    Like.objects.filter(post=post, user=request.user).delete()
    return Response({"liked": False, "post": post_dict(post, request.user)})


@api_view(["GET"])
def post_comments(request, post_id):
    post = get_object_or_404(Post, id=post_id)
    qs = Comment.objects.filter(post=post, parent__isnull=True).select_related("author").prefetch_related("replies__author")
    comments, page = cursor_page(qs, request, limit=10, order="created_at")
    return Response({"comments": [comment_dict(comment, request.user) for comment in comments], **page})
