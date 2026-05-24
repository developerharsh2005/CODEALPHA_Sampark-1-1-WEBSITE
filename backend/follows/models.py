from django.db import models
from django.db.models import F, Q


class Follow(models.Model):
    follower = models.ForeignKey("users.User", on_delete=models.CASCADE, related_name="following")
    following = models.ForeignKey("users.User", on_delete=models.CASCADE, related_name="followers")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=["follower", "following"], name="unique_follow_pair"),
            models.CheckConstraint(check=~Q(follower=F("following")), name="prevent_self_follow"),
        ]
        ordering = ["-created_at"]
