"""SQLModel database tables for Amuma."""

from datetime import datetime, timezone
from typing import Optional
from sqlmodel import Field, SQLModel


def utc_now() -> datetime:
    return datetime.now(timezone.utc)


class User(SQLModel, table=True):
    """Registered user account. Passwords are stored strictly as salted hashes."""

    id: Optional[int] = Field(default=None, primary_key=True)
    display_name: str = Field(max_length=40, index=True)
    email: str = Field(max_length=120, unique=True, index=True)
    bio: str = Field(default="Learning, creating, and finding joy in everyday moments.", max_length=180)
    hashed_password: str
    role: str = Field(default="user", max_length=20)  # "user" or "admin"
    created_at: datetime = Field(default_factory=utc_now)


class Post(SQLModel, table=True):
    """Community story/post linked to its author via foreign key."""

    id: Optional[int] = Field(default=None, primary_key=True)
    author_id: int = Field(foreign_key="user.id", index=True)
    text: str = Field(max_length=600)
    image: str = Field(default="", max_length=60)
    image_alt: str = Field(default="", max_length=200)
    base_likes: int = Field(default=0)
    created_at: datetime = Field(default_factory=utc_now)


class PostLike(SQLModel, table=True):
    """Tracks which user liked which post (composite primary key prevents duplicates)."""

    user_id: int = Field(foreign_key="user.id", primary_key=True)
    post_id: int = Field(foreign_key="post.id", primary_key=True)


class Comment(SQLModel, table=True):
    """Comment belonging to a post and authored by a registered user."""

    id: Optional[int] = Field(default=None, primary_key=True)
    post_id: int = Field(foreign_key="post.id", index=True)
    author_id: int = Field(foreign_key="user.id", index=True)
    text: str = Field(max_length=240)
    created_at: datetime = Field(default_factory=utc_now)
