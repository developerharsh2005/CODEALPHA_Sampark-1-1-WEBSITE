from pathlib import Path

from django.conf import settings
from django.conf.urls.static import static
from django.http import FileResponse
from django.urls import path, re_path
from django.views.static import serve

from backend.users import views as user_views
from backend.posts import views as post_views
from backend.comments import views as comment_views
from backend.notifications import views as notification_views
from backend.search import views as search_views
from backend.hashtags import views as hashtag_views


def frontend_shell(_request):
    return FileResponse(open(Path(settings.BASE_DIR) / "frontend" / "index.html", "rb"))


urlpatterns = [
    path("api/auth/register", user_views.register),
    path("api/auth/login", user_views.login),
    path("api/auth/logout", user_views.logout),
    path("api/auth/refresh", user_views.refresh),
    path("api/users/suggestions", user_views.suggestions),
    path("api/users/<int:user_id>", user_views.user_detail),
    path("api/users/<int:user_id>/follow", user_views.follow_toggle),
    path("api/users/<int:user_id>/followers", user_views.followers),
    path("api/users/<int:user_id>/following", user_views.following),
    path("api/users/<int:user_id>/posts", user_views.user_posts),
    path("api/posts/feed", post_views.feed),
    path("api/posts/explore", post_views.explore),
    path("api/posts", post_views.posts_collection),
    path("api/posts/<int:post_id>", post_views.post_detail),
    path("api/posts/<int:post_id>/like", post_views.like_toggle),
    path("api/posts/<int:post_id>/comments", post_views.post_comments),
    path("api/comments", comment_views.comments_collection),
    path("api/comments/<int:comment_id>", comment_views.comment_detail),
    path("api/notifications", notification_views.notifications),
    path("api/notifications/read-all", notification_views.read_all),
    path("api/search", search_views.search),
    path("api/hashtags/<str:tag>/posts", hashtag_views.hashtag_posts),
    path("frontend/<path:path>", serve, {"document_root": Path(settings.BASE_DIR) / "frontend"}),
    re_path(r"^(?!api/|media/|static/).*$", frontend_shell),
] + static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
