import hashlib
import uuid
from datetime import timedelta

import jwt
from django.conf import settings
from django.utils import timezone
from rest_framework import exceptions


def _secret():
    if not settings.JWT_SECRET:
        if settings.DEBUG:
            return settings.SECRET_KEY
        raise RuntimeError("JWT_SECRET must be configured in production.")
    return settings.JWT_SECRET


def token_hash(token):
    return hashlib.sha256(token.encode("utf-8")).hexdigest()


def make_access_token(user):
    now = timezone.now()
    payload = {
        "iss": settings.JWT_ISSUER,
        "typ": "access",
        "sub": str(user.id),
        "iat": int(now.timestamp()),
        "exp": int((now + timedelta(minutes=settings.ACCESS_TOKEN_MINUTES)).timestamp()),
    }
    return jwt.encode(payload, _secret(), algorithm="HS256")


def make_refresh_token(user):
    now = timezone.now()
    jti = str(uuid.uuid4())
    payload = {
        "iss": settings.JWT_ISSUER,
        "typ": "refresh",
        "sub": str(user.id),
        "jti": jti,
        "iat": int(now.timestamp()),
        "exp": int((now + timedelta(days=settings.REFRESH_TOKEN_DAYS)).timestamp()),
    }
    return jwt.encode(payload, _secret(), algorithm="HS256"), jti, now + timedelta(days=settings.REFRESH_TOKEN_DAYS)


def decode_token(token, expected_type):
    try:
        payload = jwt.decode(token, _secret(), algorithms=["HS256"], issuer=settings.JWT_ISSUER)
    except jwt.ExpiredSignatureError as exc:
        raise exceptions.AuthenticationFailed("Token has expired.") from exc
    except jwt.InvalidTokenError as exc:
        raise exceptions.AuthenticationFailed("Invalid token.") from exc
    if payload.get("typ") != expected_type:
        raise exceptions.AuthenticationFailed("Wrong token type.")
    return payload
