from django.db import models


class Notification(models.Model):
    LIKE = "like"
    COMMENT = "comment"
    FOLLOW = "follow"
    TYPE_CHOICES = [(LIKE, "Like"), (COMMENT, "Comment"), (FOLLOW, "Follow")]

    recipient = models.ForeignKey("users.User", on_delete=models.CASCADE, related_name="notifications")
    actor = models.ForeignKey("users.User", on_delete=models.CASCADE, related_name="actor_notifications")
    type = models.CharField(max_length=20, choices=TYPE_CHOICES)
    target_id = models.PositiveBigIntegerField()
    is_read = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]
