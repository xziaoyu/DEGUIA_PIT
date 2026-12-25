"""Authentication routes: register, JSON login, OAuth2 Swagger login, and /me."""

from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import OAuth2PasswordRequestForm
from sqlmodel import Session, func, select

from backend.database import get_session
from backend.models import Post, User
from backend.schemas import TokenResponse, UserLogin, UserMe, UserRegister
from backend.security import (
    create_access_token,
    get_current_user,
    hash_password,
    verify_password,
)

router = APIRouter(prefix="/auth", tags=["Auth"])


def _build_user_me(user: User, session: Session) -> UserMe:
    post_count = session.exec(
        select(func.count()).select_from(Post).where(Post.author_id == user.id)
    ).one()
    return UserMe(
        id=user.id,
        display_name=user.display_name,
        email=user.email,
        bio=user.bio,
        role=user.role,
        post_count=post_count,
        created_at=user.created_at,
    )


def _normalize_email(email: str) -> str:
    return email.strip().lower()


@router.post(
    "/register",
    response_model=TokenResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Register a new user account",
    responses={
        400: {"description": "Invalid input or email already registered"},
    },
)
def register(payload: UserRegister, session: Session = Depends(get_session)):
    """Create a new standard (`user` role) account and return a JWT access token."""
    display_name = payload.display_name.strip()
    email = _normalize_email(payload.email)

    if not display_name:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Display name cannot be blank.")
    if "@" not in email or "." not in email.split("@")[-1]:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Please enter a valid email address.")

    existing = session.exec(select(User).where(User.email == email)).first()
    if existing:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="An account with this email already exists.",
        )

    user = User(
        display_name=display_name,
        email=email,
        hashed_password=hash_password(payload.password),
        role="user",
    )
    session.add(user)
    session.commit()
    session.refresh(user)

    token = create_access_token(user.id, user.role)
    return TokenResponse(access_token=token, user=_build_user_me(user, session))


@router.post(
    "/login",
    response_model=TokenResponse,
    summary="Log in with email and password (JSON)",
    responses={
        401: {"description": "Invalid email or password"},
    },
)
def login(payload: UserLogin, session: Session = Depends(get_session)):
    """Authenticate a user via JSON body and return a signed JWT Bearer token."""
    email = _normalize_email(payload.email)
    user = session.exec(select(User).where(User.email == email)).first()

    if not user or not verify_password(payload.password, user.hashed_password):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect email or password.",
            headers={"WWW-Authenticate": "Bearer"},
        )

    token = create_access_token(user.id, user.role)
    return TokenResponse(access_token=token, user=_build_user_me(user, session))


@router.post(
    "/token",
    response_model=TokenResponse,
    summary="OAuth2 token login (for Swagger UI Authorize button)",
    responses={
        401: {"description": "Invalid credentials"},
    },
)
def login_for_access_token(
    form_data: OAuth2PasswordRequestForm = Depends(),
    session: Session = Depends(get_session),
):
    """Accepts form-encoded `username` (email) and `password` for Swagger UI OAuth2 authorization."""
    email = _normalize_email(form_data.username)
    user = session.exec(select(User).where(User.email == email)).first()

    if not user or not verify_password(form_data.password, user.hashed_password):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect email or password.",
            headers={"WWW-Authenticate": "Bearer"},
        )

    token = create_access_token(user.id, user.role)
    return TokenResponse(access_token=token, user=_build_user_me(user, session))


@router.get(
    "/me",
    response_model=UserMe,
    summary="Get the currently authenticated user",
    responses={
        401: {"description": "Missing, invalid, or expired Bearer token"},
    },
)
def read_current_user(
    current_user: User = Depends(get_current_user),
    session: Session = Depends(get_session),
):
    """Return profile information for the logged-in user identified by the JWT."""
    return _build_user_me(current_user, session)
