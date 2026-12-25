"""Pydantic request and response schemas for clean API docs and validation."""

from datetime import datetime
from typing import List, Optional
from pydantic import BaseModel, Field

ALLOWED_IMAGES = {"", "community.png", "wellbeing.png", "creative.png"}


# --- Auth & User Schemas ---

class UserRegister(BaseModel):
    display_name: str = Field(..., min_length=1, max_length=40, examples=["Jason"])
    email: str = Field(..., min_length=5, max_length=120, examples=["jason@amuma.local"])
    password: str = Field(..., min_length=8, max_length=128, examples=["StrongPass123!"])


class UserLogin(BaseModel):
    email: str = Field(..., examples=["jason@amuma.local"])
    password: str = Field(..., examples=["JasonPass123!"])


class UserProfileUpdate(BaseModel):
    display_name: str = Field(..., min_length=1, max_length=40, examples=["Jason Ray"])
    bio: str = Field(..., min_length=1, max_length=180, examples=["BSDS 3B student building Amuma with care."])


class UserPublic(BaseModel):
    id: int
    display_name: str
    bio: str
    role: str
    post_count: int = 0
    created_at: datetime


class UserMe(UserPublic):
    email: str


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: UserMe


# --- Comment Schemas ---

class CommentCreate(BaseModel):
    text: str = Field(..., min_length=1, max_length=240, examples=["Maayong pagkapaambit!"])


class CommentOut(BaseModel):
    id: int
    post_id: int
    author_id: int
    author_name: str
    text: str
    can_delete: bool = False
    created_at: datetime


# --- Post Schemas ---

class PostCreate(BaseModel):
    text: str = Field(..., min_length=1, max_length=600, examples=["Maayong adlaw, Amuma!"])
    image: str = Field(default="", max_length=60, examples=[""])
    image_alt: str = Field(default="", max_length=200, examples=[""])


class PostUpdate(BaseModel):
    text: str = Field(..., min_length=1, max_length=600, examples=["Updated story text."])


class PostOut(BaseModel):
    id: int
    author_id: int
    author_name: str
    author_role: str
    text: str
    image: str
    image_alt: str
    like_count: int
    liked_by_me: bool
    can_edit: bool
    can_delete: bool
    comments: List[CommentOut] = []
    created_at: datetime


class LikeToggleOut(BaseModel):
    post_id: int
    like_count: int
    liked_by_me: bool


class MessageOut(BaseModel):
    message: str
