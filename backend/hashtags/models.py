from django.db import models


class Hashtag(models.Model):
    name = models.SlugField(max_length=50, unique=True)

    def __str__(self):
        return f"#{self.name}"

    class Meta:
        ordering = ["name"]
