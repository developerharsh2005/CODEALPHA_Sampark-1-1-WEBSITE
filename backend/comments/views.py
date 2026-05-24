from django.shortcuts import get_object_or_404
from rest_framework.decorators import api_view, parser_classes
from rest_framework.parsers import JSONParser
from rest_framework.response import Response

from backend.config.api import comment_dict, require_user, sanitize_text
from backend.notifications.models import Notification
from backend.posts.models import Post
from .models import Comment


@api_view(["POST"])
@parser_classes([JSONParser])
def comments_collection(request):
    auth_error = require_user(request)
    if auth_error:
        return auth_error
    post = get_object_or_404(Post, id=request.data.get("post_id"))
    body = sanitize_text(request.data.get("body"), 300)
    if not body:
        return Response({"detail": "Comment body is required."}, status=400)
    parent = None
    parent_id = request.data.get("parent_id")
    if parent_id:
        parent = get_object_or_404(Comment, id=parent_id, post=post)
        if parent.parent_id:
            return Response({"detail": "Replies can only be one level deep."}, status=400)
    comment = Comment.objects.create(post=post, author=request.user, body=body, parent=parent)
    if post.author_id != request.user.id:
        Notification.objects.create(recipient=post.author, actor=request.user, type=Notification.COMMENT, target_id=post.id)
    return Response({"comment": comment_dict(comment, request.user), "comment_count": post.comments.count()}, status=201)


@api_view(["DELETE"])
def comment_detail(request, comment_id):
    auth_error = require_user(request)
    if auth_error:
        return auth_error
    comment = get_object_or_404(Comment, id=comment_id)
    if comment.author_id != request.user.id:
        return Response({"detail": "You can only delete your own comments."}, status=403)
    post = comment.post
    comment.delete()
    return Response({"detail": "Comment deleted.", "comment_count": post.comments.count()})
