from django.shortcuts import get_object_or_404
from rest_framework.decorators import api_view
from rest_framework.response import Response

from backend.config.api import require_user, sanitize_text, user_public_dict
from backend.posts.models import Post
from .models import Notification


def _notification_dict(notification, viewer):
    action = {
        Notification.LIKE: "liked your post",
        Notification.COMMENT: "commented on your post",
        Notification.FOLLOW: "started following you",
    }[notification.type]
    post_preview = ""
    url = f"/users/{notification.actor_id}"
    if notification.type in {Notification.LIKE, Notification.COMMENT}:
        post = Post.objects.filter(id=notification.target_id).first()
        if post:
            post_preview = sanitize_text(post.content, 80)
            url = f"/posts/{post.id}"
    return {
        "id": notification.id,
        "type": notification.type,
        "actor": user_public_dict(notification.actor, viewer),
        "action": action,
        "target_id": notification.target_id,
        "target_preview": post_preview,
        "is_read": notification.is_read,
        "created_at": notification.created_at.isoformat(),
        "url": url,
    }


@api_view(["GET"])
def notifications(request):
    auth_error = require_user(request)
    if auth_error:
        return auth_error
    rows = list(Notification.objects.filter(recipient=request.user).select_related("actor")[:40])
    unread = Notification.objects.filter(recipient=request.user, is_read=False).count()
    if request.GET.get("mark_read") == "1":
        Notification.objects.filter(recipient=request.user, is_read=False).update(is_read=True)
    return Response({"notifications": [_notification_dict(row, request.user) for row in rows], "unread_count": unread})


@api_view(["PATCH"])
def read_all(request):
    auth_error = require_user(request)
    if auth_error:
        return auth_error
    Notification.objects.filter(recipient=request.user, is_read=False).update(is_read=True)
    return Response({"unread_count": 0})
