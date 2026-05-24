from django.db import models


def post_image_path(instance, filename):
    ext = filename.rsplit(".", 1)[-1].lower() if "." in filename else "jpg"
    return f"posts/{instance.author_id}/{filename.rsplit('.', 1)[0]}.{ext}"


class Post(models.Model):
    author = models.ForeignKey("users.User", on_delete=models.CASCADE, related_name="posts")
    content = models.CharField(max_length=500)
    image = models.ImageField(upload_to=post_image_path, blank=True, null=True)
    hashtags = models.ManyToManyField("hashtags.Hashtag", through="PostHashtag", related_name="posts", blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.author.username}: {self.content[:40]}"


class Like(models.Model):
    post = models.ForeignKey(Post, on_delete=models.CASCADE, related_name="likes")
    user = models.ForeignKey("users.User", on_delete=models.CASCADE, related_name="likes")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [models.UniqueConstraint(fields=["post", "user"], name="unique_post_like")]
        ordering = ["-created_at"]


class PostHashtag(models.Model):
    post = models.ForeignKey(Post, on_delete=models.CASCADE)
    hashtag = models.ForeignKey("hashtags.Hashtag", on_delete=models.CASCADE)

    class Meta:
        constraints = [models.UniqueConstraint(fields=["post", "hashtag"], name="unique_post_hashtag")]
