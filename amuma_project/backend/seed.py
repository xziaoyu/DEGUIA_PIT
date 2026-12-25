"""Seeds initial Amuma demo accounts and the 3 original sample posts."""

from sqlmodel import Session, select

from backend.database import engine
from backend.models import Post, User
from backend.security import hash_password


def seed_database() -> None:
    """Insert sample users and posts only when the database is empty."""
    with Session(engine) as session:
        existing_user = session.exec(select(User)).first()
        if existing_user:
            return

        george = User(
            display_name="George Bugwak",
            email="george@amuma.local",
            bio="Taking slow days and sharing gentle reminders.",
            hashed_password=hash_password("GeorgePass123!"),
            role="user",
        )
        bossing = User(
            display_name="Bossing",
            email="bossing@amuma.local",
            bio="Studying hard for Mang Inasal.",
            hashed_password=hash_password("BossingPass123!"),
            role="user",
        )
        jason = User(
            display_name="Jason",
            email="jason@amuma.local",
            bio="Learning, creating, and finding joy in everyday moments.",
            hashed_password=hash_password("JasonPass123!"),
            role="user",
        )
        admin = User(
            display_name="Amuma Admin",
            email="admin@amuma.local",
            bio="Community moderator helping keep Amuma safe and caring.",
            hashed_password=hash_password("AdminPass123!"),
            role="admin",
        )

        session.add_all([george, bossing, jason, admin])
        session.commit()
        for user in (george, bossing, jason, admin):
            session.refresh(user)

        posts = [
            Post(
                author_id=george.id,
                text="A gentle reminder that you do not need to share everything to feel connected. Make a little time for yourself today. \U0001f33f",
                image="wellbeing.png",
                image_alt="Illustration of a peaceful person surrounded by plants",
                base_likes=12,
            ),
            Post(
                author_id=bossing.id,
                text="Study sako kay aron unya kaon kos mang inasal:))",
                image="creative.png",
                image_alt="Illustration of a person working at a desk beside a window",
                base_likes=8,
            ),
            Post(
                author_id=jason.id,
                text="Hello, Amuma! Bago rako diri.",
                image="",
                image_alt="",
                base_likes=0,
            ),
        ]
        session.add_all(posts)
        session.commit()
