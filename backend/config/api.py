import re
import uuid
from datetime import datetime, timezone as dt_timezone

import bcrypt
from django.core.exceptions import ValidationError
from django.db.models import Count
from django.utils import timezone
from django.utils.html import strip_tags
from rest_framework.response import Response


HASHTAG_RE = re.compile(r"(?<!\w)#([A-Za-z0-9_]{1,50})")
ALLOWED_IMAGE_TYPES = {"image/jpeg": ".jpg", "image/png": ".png", "image/webp": ".webp"}
MAX_IMAGE_SIZE = 5 * 1024 * 1024


def require_user(request):
    if not request.user:
        return Response({"detail": "Authentication required."}, status=401)
    return None


def sanitize_text(value, max_len=None):
    text = strip_tags(str(value or "")).strip()
    text = re.sub(r"\s+", " ", text)
    if max_len is not None:
        text = text[:max_len]
    return text


def strong_password(password):
    if not password or len(password) < 8 or len(password.encode("utf-8")) > 72:
        return False
    checks = [
        re.search(r"[a-z]", password),
        re.search(r"[A-Z]", password),
        re.search(r"\d", password),
        re.search(r"[^A-Za-z0-9]", password),
    ]
    return all(checks)


def hash_password(password):
    salt = bcrypt.gensalt(rounds=12)
    return bcrypt.hashpw(password.encode("utf-8"), salt).decode("utf-8")


def verify_password(password, password_hash):
    try:
        return bcrypt.checkpw(password.encode("utf-8"), password_hash.encode("utf-8"))
    except ValueError:
        return False


def get_ip(request):
    forwarded = request.META.get("HTTP_X_FORWARDED_FOR")
    if forwarded:
        return forwarded.split(",")[0].strip()
    return request.META.get("REMOTE_ADDR", "unknown")


def validate_image_upload(file_obj):
    if not file_obj:
        return None
    if file_obj.size > MAX_IMAGE_SIZE:
        raise ValidationError("Image must be 5MB or smaller.")
    if file_obj.content_type not in ALLOWED_IMAGE_TYPES:
        raise ValidationError("Only JPG, PNG, and WEBP images are allowed.")
    original = file_obj.name.rsplit(".", 1)[0][:40] if file_obj.name else "upload"
    file_obj.name = f"{original}-{uuid.uuid4().hex}{ALLOWED_IMAGE_TYPES[file_obj.content_type]}"
    return file_obj


def extract_hashtags(text):
    return sorted({m.group(1).lower() for m in HASHTAG_RE.finditer(text or "")})


def parse_cursor(value):
    if not value:
        return None
    try:
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError:
        return None
    if timezone.is_naive(parsed):
        parsed = timezone.make_aware(parsed, dt_timezone.utc)
    return parsed


def cursor_page(qs, request, *, limit=10, order="-created_at"):
    cursor = parse_cursor(request.GET.get("cursor"))
    ascending = not order.startswith("-")
    field = order.lstrip("-")
    if cursor:
        qs = qs.filter(**{f"{field}__gt" if ascending else f"{field}__lt": cursor})
    limit = min(max(int(request.GET.get("limit", limit) or limit), 1), 25)
    rows = list(qs.order_by(order, "id" if ascending else "-id")[: limit + 1])
    has_more = len(rows) > limit
    rows = rows[:limit]
    next_cursor = rows[-1].created_at.isoformat() if has_more and rows else None
    return rows, {"next_cursor": next_cursor, "has_more": has_more}


def user_public_dict(user, viewer=None):
    followers = user.followers.count()
    following = user.following.count()
    is_following = False
    if viewer and viewer.id != user.id:
        is_following = user.followers.filter(follower=viewer).exists()
    return {
        "id": user.id,
        "username": user.username,
        "email": user.email if viewer and viewer.id == user.id else None,
        "display_name": user.display_name or user.username,
        "bio": user.bio,
        "avatar_url": user.avatar.url if user.avatar else "/frontend/assets/default-avatar.svg",
        "location": user.location,
        "website": user.website,
        "created_at": user.created_at.isoformat(),
        "stats": {"posts": user.posts.count(), "followers": followers, "following": following},
        "is_following": is_following,
        "is_self": bool(viewer and viewer.id == user.id),
    }


def comment_dict(comment, viewer=None, include_replies=True):
    replies = []
    if include_replies:
        replies = [comment_dict(reply, viewer, include_replies=False) for reply in comment.replies.order_by("created_at")]
    return {
        "id": comment.id,
        "post_id": comment.post_id,
        "body": comment.body,
        "created_at": comment.created_at.isoformat(),
        "author": user_public_dict(comment.author, viewer),
        "parent_id": comment.parent_id,
        "replies": replies,
        "can_delete": bool(viewer and viewer.id == comment.author_id),
    }


def post_dict(post, viewer=None):
    likers = list(post.likes.select_related("user").order_by("-created_at")[:2])
    names = [like.user.display_name or like.user.username for like in likers]
    like_count = post.likes.count()
    if like_count == 0:
        liked_by = ""
    elif like_count <= 2:
        liked_by = "Liked by " + " and ".join(names)
    else:
        liked_by = f"Liked by {names[0]}, {names[1]} and {like_count - 2} others"
    return {
        "id": post.id,
        "content": post.content,
        "image_url": post.image.url if post.image else "",
        "created_at": post.created_at.isoformat(),
        "updated_at": post.updated_at.isoformat(),
        "author": user_public_dict(post.author, viewer),
        "hashtags": [tag.name for tag in post.hashtags.all()],
        "like_count": like_count,
        "comment_count": post.comments.count(),
        "liked_by_me": bool(viewer and post.likes.filter(user=viewer).exists()),
        "liked_by_text": liked_by,
        "can_edit": bool(viewer and viewer.id == post.author_id),
    }


def suggestion_queryset(User, viewer):
    following_ids = viewer.following.values_list("following_id", flat=True)
    return (
        User.objects.exclude(id=viewer.id)
        .exclude(id__in=following_ids)
        .annotate(follower_total=Count("followers"))
        .order_by("-follower_total", "username")
    )
