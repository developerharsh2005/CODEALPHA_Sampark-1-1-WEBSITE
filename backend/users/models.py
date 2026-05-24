from django.db import models


def avatar_upload_path(_instance, filename):
    ext = filename.rsplit(".", 1)[-1].lower() if "." in filename else "jpg"
    return f"avatars/{_instance.username}/{filename.rsplit('.', 1)[0]}.{ext}"


class User(models.Model):
    username = models.SlugField(max_length=40, unique=True)
    email = models.EmailField(unique=True)
    password_hash = models.CharField(max_length=128)
    display_name = models.CharField(max_length=80, blank=True)
    bio = models.CharField(max_length=160, blank=True)
    avatar = models.ImageField(upload_to=avatar_upload_path, blank=True, null=True)
    location = models.CharField(max_length=80, blank=True)
    website = models.URLField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    @property
    def is_authenticated(self):
        return True

    def __str__(self):
        return self.username

    class Meta:
        ordering = ["username"]


class RefreshToken(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name="refresh_tokens")
    token_hash = models.CharField(max_length=64, unique=True)
    jti = models.CharField(max_length=64, db_index=True)
    revoked = models.BooleanField(default=False)
    expires_at = models.DateTimeField()
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]
