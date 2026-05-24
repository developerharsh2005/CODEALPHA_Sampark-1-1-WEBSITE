from django.core.management.base import BaseCommand
from django.db import transaction

from backend.comments.models import Comment
from backend.config.api import extract_hashtags, hash_password
from backend.follows.models import Follow
from backend.hashtags.models import Hashtag
from backend.notifications.models import Notification
from backend.posts.models import Like, Post
from backend.users.models import RefreshToken, User


class Command(BaseCommand):
    help = "Reset and seed Indian demo users, genuine posts, comments, likes, follows, hashtags, and notifications."

    @transaction.atomic
    def handle(self, *args, **options):
        RefreshToken.objects.all().delete()
        Notification.objects.all().delete()
        Like.objects.all().delete()
        Comment.objects.all().delete()
        Follow.objects.all().delete()
        Post.objects.all().delete()
        Hashtag.objects.all().delete()
        User.objects.all().delete()

        profiles = [
            ("aarav", "aarav.sharma@example.com", "Aarav Sharma", "Delhi-based product designer sharing simple ideas and city notes.", "New Delhi", "https://aaravsharma.in"),
            ("ananya", "ananya.iyer@example.com", "Ananya Iyer", "Bengaluru engineer, filter coffee loyalist, and weekend reader.", "Bengaluru", "https://ananyaiyer.dev"),
            ("kabir", "kabir.singh@example.com", "Kabir Singh", "Photographer documenting streets, food, and festivals across India.", "Jaipur", "https://kabirsingh.photos"),
            ("meera", "meera.nair@example.com", "Meera Nair", "Kochi teacher writing about learning, books, and community.", "Kochi", "https://meeranair.in"),
            ("rohan", "rohan.verma@example.com", "Rohan Verma", "Mumbai marketer exploring startups, cricket, and local trains.", "Mumbai", "https://rohanverma.co"),
            ("priya", "priya.kapoor@example.com", "Priya Kapoor", "Pune founder building small tools for everyday collaboration.", "Pune", "https://priyakapoor.in"),
        ]
        users = []
        for username, email, display_name, bio, location, website in profiles:
            users.append(User.objects.create(
                username=username,
                email=email,
                display_name=display_name,
                bio=bio,
                location=location,
                website=website,
                password_hash=hash_password("DemoPass!123"),
            ))

        follow_pairs = [
            (0, 1), (0, 2), (0, 5),
            (1, 0), (1, 3), (1, 5),
            (2, 0), (2, 4),
            (3, 1), (3, 2), (3, 5),
            (4, 0), (4, 2), (4, 3),
            (5, 0), (5, 1), (5, 4),
        ]
        for follower, following in follow_pairs:
            Follow.objects.create(follower=users[follower], following=users[following])

        texts = [
            "Started the morning with chai near India Gate and sketched a cleaner profile layout for a community app. Small details make people feel welcome. #design #delhi",
            "Debugged a slow API today and the fix was a missing database index. Always satisfying when one migration makes the whole feed feel lighter. #django #backend",
            "Jaipur's old lanes are full of color after sunrise. Every corner near Hawa Mahal feels like it has a story waiting for the camera. #photography #jaipur",
            "My class made a reading wall today. Each student added one line about a book they loved, and the room suddenly felt more alive. #teaching #books",
            "Mumbai local trains are crowded, but they also teach rhythm, patience, and how to finish a pitch deck with one hand on the rail. #mumbai #work",
            "Built a small checklist for our team standup. Clear notes, fewer meetings, better follow-through. Sometimes the simplest tools win. #startup #product",
            "Bengaluru rain arrived right before evening coffee. Perfect weather to review pull requests and listen to old Hindi songs. #bengaluru #coding",
            "Tried a new thali place in Jaipur today. The dal baati churma was excellent and the owner remembered every regular by name. #food #community",
            "A parent told me their child started reading aloud at home. That one sentence made the entire week worth it. #education #kochi",
            "Met two founders in Bandra who are solving boring but important business problems. India needs more practical products like that. #startups #india",
            "The best social apps do not shout for attention. They help you find your people, talk honestly, and leave feeling lighter. #social #sampark",
            "Spent Sunday cleaning my workspace and backing up old photos. Found a college picture that deserves its own post someday. #memories",
            "Kerala evenings have a special softness after rain. The streets smell of wet earth, tea, and jasmine from nearby homes. #kochi #life",
            "Design review note for myself: if a button needs explanation, the design probably needs another pass. #ux #product",
            "Watched kids play cricket in a narrow lane with a plastic chair as wickets. The rules were flexible, the joy was not. #cricket #neighborhood",
            "Learning to write better commit messages. Future teammates deserve context, not detective work. #engineering #teamwork",
            "Pune traffic was heavy, but the conversation with a customer made the trip worth it. Real feedback beats every assumption. #founder #pune",
            "A clean notification system should feel like a helpful tap on the shoulder, not a loudspeaker. #notifications #product",
        ]
        posts = []
        for idx, text in enumerate(texts):
            post = Post.objects.create(author=users[idx % len(users)], content=text)
            tags = []
            for name in extract_hashtags(text):
                tag, _ = Hashtag.objects.get_or_create(name=name)
                tags.append(tag)
            post.hashtags.set(tags)
            posts.append(post)

        for idx in range(20):
            post = posts[idx % len(posts)]
            author = users[(idx + 1) % len(users)]
            parent = None
            if idx in {5, 11, 17}:
                parent = Comment.objects.filter(post=post, parent__isnull=True).first()
            body = [
                "This feels very relatable. Thanks for sharing it.",
                "Loved this perspective, especially the part about community.",
                "That sounds like a day worth remembering.",
                "Simple, honest, and nicely written.",
                "I have seen the same thing in my city too.",
            ][idx % 5]
            comment = Comment.objects.create(post=post, author=author, parent=parent, body=body)
            if post.author != author:
                Notification.objects.create(recipient=post.author, actor=author, type=Notification.COMMENT, target_id=post.id)

        for idx, post in enumerate(posts):
            for user in users:
                if user != post.author and (user.id + post.id + idx) % 2 == 0:
                    Like.objects.create(post=post, user=user)
                    Notification.objects.create(recipient=post.author, actor=user, type=Notification.LIKE, target_id=post.id)

        for follow in Follow.objects.all():
            Notification.objects.create(recipient=follow.following, actor=follow.follower, type=Notification.FOLLOW, target_id=follow.follower_id)

        self.stdout.write(self.style.SUCCESS("Reset old data and seeded Indian demo users. Login with aarav/ananya/kabir/meera/rohan/priya and password DemoPass!123."))
