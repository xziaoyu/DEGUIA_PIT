"""User profile endpoints with authentication and owner-only edits."""

from fastapi import APIRouter, Depends, HTTPException, status
from sqlmodel import Session, func, select

from backend.database import get_session
from backend.models import Post, User
from backend.schemas import UserMe, UserProfileUpdate, UserPublic
from backend.security import get_current_user

router = APIRouter(prefix="/users", tags=["Users"])


def _post_count(user_id: int, session: Session) -> int:
    return session.exec(
        select(func.count()).select_from(Post).where(Post.author_id == user_id)
    ).one()


@router.get(
    "/me",
    response_model=UserMe,
    summary="Get your own profile",
    responses={401: {"description": "Authentication required"}},
)
def get_my_profile(
    current_user: User = Depends(get_current_user),
    session: Session = Depends(get_session),
):
    """Return the logged-in user's full profile (including email and post count)."""
    return UserMe(
        id=current_user.id,
        display_name=current_user.display_name,
        email=current_user.email,
        bio=current_user.bio,
        role=current_user.role,
        post_count=_post_count(current_user.id, session),
        created_at=current_user.created_at,
    )


@router.put(
    "/me",
    response_model=UserMe,
    summary="Update your own profile",
    responses={
        400: {"description": "Display name or bio is blank/invalid"},
        401: {"description": "Authentication required"},
    },
)
def update_my_profile(
    payload: UserProfileUpdate,
    current_user: User = Depends(get_current_user),
    session: Session = Depends(get_session),
):
    """Update the authenticated user's display name (max 40 chars) and bio (max 180 chars)."""
    display_name = payload.display_name.strip()
    bio = payload.bio.strip()

    if not display_name or not bio:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Display name and bio cannot be empty or whitespace only.",
        )

    current_user.display_name = display_name
    current_user.bio = bio
    session.add(current_user)
    session.commit()
    session.refresh(current_user)

    return UserMe(
        id=current_user.id,
        display_name=current_user.display_name,
        email=current_user.email,
        bio=current_user.bio,
        role=current_user.role,
        post_count=_post_count(current_user.id, session),
        created_at=current_user.created_at,
    )


@router.get(
    "/{user_id}",
    response_model=UserPublic,
    summary="View a public user profile",
    responses={404: {"description": "User not found"}},
)
def get_public_profile(user_id: int, session: Session = Depends(get_session)):
    """Return non-sensitive public profile info (email and password hash are never exposed)."""
    user = session.get(User, user_id)
    if not user:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found.")

    return UserPublic(
        id=user.id,
        display_name=user.display_name,
        bio=user.bio,
        role=user.role,
        post_count=_post_count(user.id, session),
        created_at=user.created_at,
    )
