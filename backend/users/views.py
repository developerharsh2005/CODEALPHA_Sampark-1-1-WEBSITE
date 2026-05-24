from django.core.cache import cache
from django.core.exceptions import ValidationError
from django.db import IntegrityError
from django.shortcuts import get_object_or_404
from django.utils import timezone
import re
from rest_framework.decorators import api_view, parser_classes
from rest_framework.parsers import JSONParser, MultiPartParser, FormParser
from rest_framework.response import Response

from backend.config.api import (
    get_ip,
    hash_password,
    require_user,
    sanitize_text,
    strong_password,
    suggestion_queryset,
    user_public_dict,
    validate_image_upload,
    verify_password,
)
from backend.config.tokens import decode_token, make_access_token, make_refresh_token, token_hash
from backend.follows.models import Follow
from backend.notifications.models import Notification
from backend.posts.models import Post
from backend.config.api import cursor_page, post_dict
from .models import User
from .models import User as UserModel
from .tokens import RefreshToken


LOGIN_BLOCK_SECONDS = 15 * 60


def _lockout_key(request):
    return f"login-fails:{get_ip(request)}"


def _login_block_key(request):
    return f"login-block:{get_ip(request)}"


def _record_failed_login(request):
    key = _lockout_key(request)
    count = cache.get(key, 0) + 1
    cache.set(key, count, LOGIN_BLOCK_SECONDS)
    if count >= 5:
        cache.set(_login_block_key(request), True, LOGIN_BLOCK_SECONDS)


@api_view(["POST"])
@parser_classes([JSONParser])
def register(request):
    username = sanitize_text(request.data.get("username", "")).lower()
    email = sanitize_text(request.data.get("email", "")).lower()
    password = request.data.get("password", "")
    display_name = sanitize_text(request.data.get("display_name", username), 80)

    if not username or not email or not password:
        return Response({"detail": "Username, email, and password are required."}, status=400)
    if not strong_password(password):
        return Response({"detail": "Password must be 8+ characters with upper, lower, number, and symbol."}, status=400)
    if User.objects.filter(username=username).exists():
        return Response({"detail": "Username is already taken."}, status=400)
    if User.objects.filter(email=email).exists():
        return Response({"detail": "Email is already registered."}, status=400)

    user = User.objects.create(username=username, email=email, display_name=display_name, password_hash=hash_password(password))
    access = make_access_token(user)
    refresh_token, jti, expires_at = make_refresh_token(user)
    RefreshToken.objects.create(user=user, token_hash=token_hash(refresh_token), jti=jti, expires_at=expires_at)
    return Response({"user": user_public_dict(user, user), "access": access, "refresh": refresh_token}, status=201)


@api_view(["POST"])
@parser_classes([JSONParser])
def login(request):
    if cache.get(_login_block_key(request)):
        return Response({"detail": "Too many failed attempts. Try again in 15 minutes."}, status=423)

    identifier = sanitize_text(request.data.get("identifier") or request.data.get("username") or request.data.get("email"), 120).lower()
    password = request.data.get("password", "")
    user = User.objects.filter(username=identifier).first() or User.objects.filter(email=identifier).first()
    if not user or not verify_password(password, user.password_hash):
        _record_failed_login(request)
        return Response({"detail": "Invalid credentials."}, status=401)

    cache.delete(_lockout_key(request))
    cache.delete(_login_block_key(request))
    access = make_access_token(user)
    refresh_token, jti, expires_at = make_refresh_token(user)
    RefreshToken.objects.create(user=user, token_hash=token_hash(refresh_token), jti=jti, expires_at=expires_at)
    return Response({"user": user_public_dict(user, user), "access": access, "refresh": refresh_token})


@api_view(["POST"])
@parser_classes([JSONParser])
def logout(request):
    auth_error = require_user(request)
    if auth_error:
        return auth_error
    refresh_token = request.data.get("refresh")
    if refresh_token:
        RefreshToken.objects.filter(user=request.user, token_hash=token_hash(refresh_token)).update(revoked=True)
    return Response({"detail": "Logged out."})


@api_view(["POST"])
@parser_classes([JSONParser])
def refresh(request):
    refresh_token = request.data.get("refresh")
    if not refresh_token:
        return Response({"detail": "Refresh token is required."}, status=400)
    payload = decode_token(refresh_token, expected_type="refresh")
    stored = RefreshToken.objects.filter(
        user_id=payload.get("sub"),
        jti=payload.get("jti"),
        token_hash=token_hash(refresh_token),
        revoked=False,
        expires_at__gt=timezone.now(),
    ).select_related("user").first()
    if not stored:
        return Response({"detail": "Refresh token is invalid or revoked."}, status=401)
    return Response({"access": make_access_token(stored.user), "user": user_public_dict(stored.user, stored.user)})


@api_view(["GET", "PUT"])
@parser_classes([JSONParser, MultiPartParser, FormParser])
def user_detail(request, user_id):
    user = get_object_or_404(User, id=user_id)
    if request.method == "GET":
        return Response({"user": user_public_dict(user, request.user)})

    auth_error = require_user(request)
    if auth_error:
        return auth_error
    if request.user.id != user.id:
        return Response({"detail": "You can only edit your own profile."}, status=403)

    if "username" in request.data:
        username = sanitize_text(request.data.get("username"), 40).lower()
        if not username:
            return Response({"detail": "Username is required."}, status=400)
        if not re.match(r"^[a-z0-9_-]{3,40}$", username):
            return Response({"detail": "Username must be 3-40 characters using letters, numbers, underscores, or hyphens."}, status=400)
        if User.objects.exclude(id=user.id).filter(username=username).exists():
            return Response({"detail": "Username is already taken."}, status=400)
        user.username = username

    for field, max_len in [("display_name", 80), ("bio", 160), ("location", 80)]:
        if field in request.data:
            setattr(user, field, sanitize_text(request.data.get(field), max_len))
    if "website" in request.data:
        user.website = sanitize_text(request.data.get("website"), 200)
    if "email" in request.data:
        email = sanitize_text(request.data.get("email"), 254).lower()
        if User.objects.exclude(id=user.id).filter(email=email).exists():
            return Response({"detail": "Email is already registered."}, status=400)
        user.email = email
    new_password = request.data.get("new_password") or request.data.get("password") or ""
    if new_password:
        current_password = request.data.get("current_password") or ""
        confirm_password = request.data.get("confirm_password") or ""
        if not verify_password(current_password, user.password_hash):
            return Response({"detail": "Current password is incorrect."}, status=400)
        if confirm_password and new_password != confirm_password:
            return Response({"detail": "New password and confirmation do not match."}, status=400)
        if not strong_password(new_password):
            return Response({"detail": "New password must be 8+ characters with upper, lower, number, and symbol."}, status=400)
        user.password_hash = hash_password(new_password)
    if "avatar" in request.FILES:
        try:
            user.avatar = validate_image_upload(request.FILES["avatar"])
        except ValidationError as exc:
            return Response({"detail": exc.message}, status=400)
    user.save()
    return Response({"user": user_public_dict(user, request.user)})


@api_view(["POST", "DELETE"])
def follow_toggle(request, user_id):
    auth_error = require_user(request)
    if auth_error:
        return auth_error
    target = get_object_or_404(User, id=user_id)
    if target.id == request.user.id:
        return Response({"detail": "You cannot follow yourself."}, status=400)

    if request.method == "POST":
        try:
            follow, created = Follow.objects.get_or_create(follower=request.user, following=target)
        except IntegrityError:
            return Response({"detail": "Invalid follow relationship."}, status=400)
        if created:
            Notification.objects.create(recipient=target, actor=request.user, type=Notification.FOLLOW, target_id=request.user.id)
        return Response({"following": True, "user": user_public_dict(target, request.user)})

    Follow.objects.filter(follower=request.user, following=target).delete()
    return Response({"following": False, "user": user_public_dict(target, request.user)})


@api_view(["GET"])
def followers(request, user_id):
    user = get_object_or_404(User, id=user_id)
    rows = Follow.objects.filter(following=user).select_related("follower").order_by("-created_at")
    return Response({"users": [user_public_dict(row.follower, request.user) for row in rows]})


@api_view(["GET"])
def following(request, user_id):
    user = get_object_or_404(User, id=user_id)
    rows = Follow.objects.filter(follower=user).select_related("following").order_by("-created_at")
    return Response({"users": [user_public_dict(row.following, request.user) for row in rows]})


@api_view(["GET"])
def suggestions(request):
    auth_error = require_user(request)
    if auth_error:
        return auth_error
    users = suggestion_queryset(UserModel, request.user)[:5]
    return Response({"users": [user_public_dict(user, request.user) for user in users]})


@api_view(["GET"])
def user_posts(request, user_id):
    user = get_object_or_404(User, id=user_id)
    qs = Post.objects.filter(author=user).select_related("author").prefetch_related("hashtags")
    posts, page = cursor_page(qs, request, limit=10, order="-created_at")
    return Response({"posts": [post_dict(post, request.user) for post in posts], **page})
