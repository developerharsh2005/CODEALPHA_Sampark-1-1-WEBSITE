# Sampark 1-1

Sampark 1-1 is a full-stack social media MVP built with Django 5, Django REST Framework, PostgreSQL-ready models, JWT auth, bcrypt password hashing, local media uploads, and a vanilla HTML/CSS/JavaScript SPA.

## Local Setup

1. Create and activate a virtual environment:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
```

2. Install dependencies:

```powershell
python -m pip install -r requirements.txt
```

3. Create `.env` from `.env.example` and set `JWT_SECRET` and `DJANGO_SECRET_KEY`.

4. For SQLite dev mode, keep `DB_ENGINE=sqlite`. For PostgreSQL, set `DB_ENGINE=postgres` plus the `POSTGRES_*` variables or provide `DATABASE_URL`.

5. Run migrations and seed demo data:

```powershell
python manage.py migrate
python manage.py seed_demo
```

6. Start the app:

```powershell
python manage.py runserver 127.0.0.1:8000
```

Open [http://127.0.0.1:8000](http://127.0.0.1:8000). Demo accounts are `ava`, `miles`, `noor`, `sofia`, and `kai`, all with password `DemoPass!123`.

## Production Notes

Set `DEBUG=0`, configure a strong `JWT_SECRET`, use PostgreSQL, restrict `ALLOWED_HOSTS` and `FRONTEND_ORIGIN`, and mount `/media` behind durable storage. The upload layer is ready for a production storage backend such as S3 or Cloudinary by replacing Django's default storage configuration.

## API Documentation

| Method | Path | Auth | Body | Response |
|---|---|---:|---|---|
| POST | `/api/auth/register` | No | `username`, `email`, `password`, optional `display_name` | User, access token, refresh token |
| POST | `/api/auth/login` | No | `identifier`, `password` | User, access token, refresh token |
| POST | `/api/auth/logout` | Yes | `refresh` | Logout confirmation |
| POST | `/api/auth/refresh` | No | `refresh` | New access token, user |
| GET | `/api/users/:id` | Optional | none | Public profile, stats, follow state |
| PUT | `/api/users/:id` | Yes, own only | Multipart profile fields and optional `avatar` | Updated profile |
| POST | `/api/users/:id/follow` | Yes | none | Follow state and target profile |
| DELETE | `/api/users/:id/follow` | Yes | none | Follow state and target profile |
| GET | `/api/users/:id/followers` | Optional | none | User list |
| GET | `/api/users/:id/following` | Optional | none | User list |
| GET | `/api/users/suggestions` | Yes | none | Suggested users sorted by followers |
| GET | `/api/users/:id/posts` | Optional | `cursor` query | Cursor-paginated user posts |
| GET | `/api/posts/feed` | Yes | `cursor` query | Cursor-paginated followed + own posts |
| GET | `/api/posts/explore` | Optional | `cursor`, optional `hashtag` query | Cursor-paginated public posts |
| POST | `/api/posts` | Yes | Multipart `content`, optional `image` | Created post |
| GET | `/api/posts/:id` | Optional | none | Post detail |
| PUT | `/api/posts/:id` | Yes, own only | JSON/multipart `content`, optional `image` | Updated post |
| DELETE | `/api/posts/:id` | Yes, own only | none | Delete confirmation |
| POST | `/api/posts/:id/like` | Yes | none | Updated like state and post |
| DELETE | `/api/posts/:id/like` | Yes | none | Updated like state and post |
| GET | `/api/posts/:id/comments` | Optional | `cursor` query | Top-level comments with one reply level |
| POST | `/api/comments` | Yes | `post_id`, `body`, optional `parent_id` | Created comment, updated count |
| DELETE | `/api/comments/:id` | Yes, own only | none | Delete confirmation, updated count |
| GET | `/api/notifications` | Yes | optional `mark_read=1` query | Notifications and unread count |
| PATCH | `/api/notifications/read-all` | Yes | none | Unread count `0` |
| GET | `/api/search?q=&type=users\|posts` | Optional | query params | Matching users or posts |
| GET | `/api/hashtags/:tag/posts` | Optional | `cursor` query | Cursor-paginated posts for hashtag |

## Feature Coverage

The app implements validated registration/login, bcrypt hashes, JWT access/refresh tokens, auto-refresh on the frontend, profile editing with avatar uploads, public profiles, suggested users, posts with hashtag extraction, cursor pagination, comments and one-level replies, optimistic likes/follows, notification generation, live search, hashtag pages, responsive layouts, skeleton loading, empty states, toasts, lightbox image viewing, and dark mode.
