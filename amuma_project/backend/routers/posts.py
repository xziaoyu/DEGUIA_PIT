"""Social feed CRUD, likes, and comments with ownership/role authorization."""

from typing import List, Optional

from fastapi import APIRouter, Depends, HTTPException, Query, Response, status
from sqlmodel import Session, select

from backend.database import get_session
from backend.models import Comment, Post, PostLike, User
from backend.schemas import (
    ALLOWED_IMAGES,
    CommentCreate,
    CommentOut,
    LikeToggleOut,
    PostCreate,
    PostOut,
    PostUpdate,
)
from backend.security import (
    get_current_user,
    get_optional_current_user,
    require_owner_or_admin,
)

router = APIRouter(prefix="/posts", tags=["Posts"])


def _serialize_post(
    post: Post,
    session: Session,
    current_user: Optional[User],
) -> PostOut:
    author = session.get(User, post.author_id)
    author_name = author.display_name if author else "Former Member"
    author_role = author.role if author else "user"

    likes = session.exec(select(PostLike).where(PostLike.post_id == post.id)).all()
    like_count = post.base_likes + len(likes)
    liked_by_me = bool(current_user and any(like.user_id == current_user.id for like in likes))

    comments_rows = session.exec(
        select(Comment).where(Comment.post_id == post.id).order_by(Comment.created_at.asc())
    ).all()
    comments_out: List[CommentOut] = []
    for c in comments_rows:
        c_author = session.get(User, c.author_id)
        can_delete_comment = bool(
            current_user and (current_user.id == c.author_id or current_user.role == "admin")
        )
        comments_out.append(
            CommentOut(
                id=c.id,
                post_id=c.post_id,
                author_id=c.author_id,
                author_name=c_author.display_name if c_author else "Former Member",
                text=c.text,
                can_delete=can_delete_comment,
                created_at=c.created_at,
            )
        )

    can_modify = bool(
        current_user and (current_user.id == post.author_id or current_user.role == "admin")
    )
    return PostOut(
        id=post.id,
        author_id=post.author_id,
        author_name=author_name,
        author_role=author_role,
        text=post.text,
        image=post.image,
        image_alt=post.image_alt,
        like_count=like_count,
        liked_by_me=liked_by_me,
        can_edit=can_modify,
        can_delete=can_modify,
        comments=comments_out,
        created_at=post.created_at,
    )


@router.get(
    "",
    response_model=List[PostOut],
    summary="List community posts (public feed)",
)
def list_posts(
    mine: bool = Query(default=False, description="If true, return only the logged-in user's posts."),
    skip: int = Query(default=0, ge=0, description="Number of posts to skip for pagination."),
    limit: int = Query(default=50, ge=1, le=100, description="Maximum number of posts to return."),
    current_user: Optional[User] = Depends(get_optional_current_user),
    session: Session = Depends(get_session),
):
    """Publicly readable feed. If a Bearer token is supplied, personalizes `liked_by_me`, `can_edit`, and `can_delete`."""
    statement = select(Post).order_by(Post.created_at.desc(), Post.id.desc())
    if mine:
        if not current_user:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Log in to view your own posts.",
                headers={"WWW-Authenticate": "Bearer"},
            )
        statement = statement.where(Post.author_id == current_user.id)

    posts = session.exec(statement.offset(skip).limit(limit)).all()
    return [_serialize_post(post, session, current_user) for post in posts]


@router.get(
    "/{post_id}",
    response_model=PostOut,
    summary="Get a single post by ID",
    responses={404: {"description": "Post not found"}},
)
def get_post(
    post_id: int,
    current_user: Optional[User] = Depends(get_optional_current_user),
    session: Session = Depends(get_session),
):
    """Fetch a single post and its comments."""
    post = session.get(Post, post_id)
    if not post:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Post not found.")
    return _serialize_post(post, session, current_user)


@router.post(
    "",
    response_model=PostOut,
    status_code=status.HTTP_201_CREATED,
    summary="Create a new post",
    responses={
        400: {"description": "Invalid post text or unsupported image name"},
        401: {"description": "Authentication required"},
    },
)
def create_post(
    payload: PostCreate,
    current_user: User = Depends(get_current_user),
    session: Session = Depends(get_session),
):
    """Publish a story (1–600 non-whitespace characters) as the authenticated user."""
    text = payload.text.strip()
    if not text:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Post text cannot be empty.")

    image = payload.image.strip()
    if image not in ALLOWED_IMAGES:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Image must be one of the bundled Amuma assets.",
        )

    post = Post(
        author_id=current_user.id,
        text=text,
        image=image,
        image_alt=payload.image_alt.strip(),
        base_likes=0,
    )
    session.add(post)
    session.commit()
    session.refresh(post)
    return _serialize_post(post, session, current_user)


@router.put(
    "/{post_id}",
    response_model=PostOut,
    summary="Edit a post (owner or admin only)",
    responses={
        400: {"description": "Invalid post text"},
        401: {"description": "Authentication required"},
        403: {"description": "Only the post author or an admin may edit this post"},
        404: {"description": "Post not found"},
    },
)
def update_post(
    post_id: int,
    payload: PostUpdate,
    current_user: User = Depends(get_current_user),
    session: Session = Depends(get_session),
):
    """Update a post's text. Enforces ownership or `admin` role authorization."""
    post = session.get(Post, post_id)
    if not post:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Post not found.")

    require_owner_or_admin(post.author_id, current_user, resource_name="post")

    text = payload.text.strip()
    if not text:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Post text cannot be empty.")

    post.text = text
    session.add(post)
    session.commit()
    session.refresh(post)
    return _serialize_post(post, session, current_user)


@router.delete(
    "/{post_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Delete a post (owner or admin only)",
    responses={
        401: {"description": "Authentication required"},
        403: {"description": "Only the post author or an admin may delete this post"},
        404: {"description": "Post not found"},
    },
)
def delete_post(
    post_id: int,
    current_user: User = Depends(get_current_user),
    session: Session = Depends(get_session),
):
    """Delete a post along with all of its likes and comments. Enforces ownership or `admin` role authorization."""
    post = session.get(Post, post_id)
    if not post:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Post not found.")

    require_owner_or_admin(post.author_id, current_user, resource_name="post")

    for like in session.exec(select(PostLike).where(PostLike.post_id == post_id)).all():
        session.delete(like)
    for comment in session.exec(select(Comment).where(Comment.post_id == post_id)).all():
        session.delete(comment)

    session.delete(post)
    session.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.post(
    "/{post_id}/like",
    response_model=LikeToggleOut,
    summary="Toggle like on a post",
    responses={
        401: {"description": "Authentication required"},
        404: {"description": "Post not found"},
    },
)
def toggle_like(
    post_id: int,
    current_user: User = Depends(get_current_user),
    session: Session = Depends(get_session),
):
    """Like or unlike a post for the authenticated user and return the updated total."""
    post = session.get(Post, post_id)
    if not post:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Post not found.")

    existing = session.get(PostLike, (current_user.id, post_id))
    if existing:
        session.delete(existing)
        liked_by_me = False
    else:
        session.add(PostLike(user_id=current_user.id, post_id=post_id))
        liked_by_me = True

    session.commit()
    likes = session.exec(select(PostLike).where(PostLike.post_id == post_id)).all()
    return LikeToggleOut(
        post_id=post_id,
        like_count=post.base_likes + len(likes),
        liked_by_me=liked_by_me,
    )


@router.post(
    "/{post_id}/comments",
    response_model=CommentOut,
    status_code=status.HTTP_201_CREATED,
    summary="Add a comment to a post",
    responses={
        400: {"description": "Comment text is empty"},
        401: {"description": "Authentication required"},
        404: {"description": "Post not found"},
    },
)
def add_comment(
    post_id: int,
    payload: CommentCreate,
    current_user: User = Depends(get_current_user),
    session: Session = Depends(get_session),
):
    """Add a thoughtful comment (1–240 non-whitespace characters) to a post."""
    post = session.get(Post, post_id)
    if not post:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Post not found.")

    text = payload.text.strip()
    if not text:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Comment cannot be empty.")

    comment = Comment(post_id=post_id, author_id=current_user.id, text=text)
    session.add(comment)
    session.commit()
    session.refresh(comment)

    return CommentOut(
        id=comment.id,
        post_id=comment.post_id,
        author_id=comment.author_id,
        author_name=current_user.display_name,
        text=comment.text,
        can_delete=True,
        created_at=comment.created_at,
    )


@router.delete(
    "/{post_id}/comments/{comment_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Delete a comment (owner or admin only)",
    responses={
        401: {"description": "Authentication required"},
        403: {"description": "Only the comment author or an admin may delete this comment"},
        404: {"description": "Comment not found"},
    },
)
def delete_comment(
    post_id: int,
    comment_id: int,
    current_user: User = Depends(get_current_user),
    session: Session = Depends(get_session),
):
    """Delete a comment if the requester is its author or has the `admin` role."""
    comment = session.get(Comment, comment_id)
    if not comment or comment.post_id != post_id:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Comment not found.")

    require_owner_or_admin(comment.author_id, current_user, resource_name="comment")

    session.delete(comment)
    session.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)
