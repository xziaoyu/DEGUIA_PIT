"""Amuma FastAPI application entry point with docs, CORS, auth, and static frontend serving."""

from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from backend.database import create_db_and_tables
from backend.routers import auth, posts, users
from backend.seed import seed_database

tags_metadata = [
    {
        "name": "Auth",
        "description": "Register accounts, obtain JWT Bearer tokens, and inspect the signed-in user.",
    },
    {
        "name": "Users",
        "description": "View public profiles and update your own authenticated profile.",
    },
    {
        "name": "Posts",
        "description": "Social feed CRUD, likes, and comments with ownership and role-based authorization.",
    },
    {
        "name": "System",
        "description": "Health check and server status endpoints.",
    },
]


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Run once on startup: create SQLite tables and seed demo accounts/posts."""
    create_db_and_tables()
    seed_database()
    yield


app = FastAPI(
    title="Amuma Social Media API",
    description=(
        "Full-stack continuation of the **Amuma** midterm project (*care and nurture* in Bisaya).\n\n"
        "### Features\n"
        "- **Authentication:** Salted PBKDF2-HMAC-SHA256 password hashing + signed HS256 JWT tokens.\n"
        "- **Authorization:** Protected mutations require a Bearer token; editing/deleting posts and "
        "comments requires **ownership or the `admin` role** (`403 Forbidden` otherwise).\n"
        "- **Database:** SQLite via **SQLModel** ORM with modular FastAPI `APIRouter` groups.\n"
        "- **Interactive Docs:** Click **Authorize** at the top right and log in with "
        "`jason@amuma.local` / `JasonPass123!` (standard user) or "
        "`admin@amuma.local` / `AdminPass123!` (moderator)."
    ),
    version="1.0.0",
    openapi_tags=tags_metadata,
    lifespan=lifespan,
)

# Allow local frontend dev servers (Live Server, Vite, localhost, etc.)
origins = [
    "http://127.0.0.1:8000",
    "http://localhost:8000",
    "http://127.0.0.1:5500",
    "http://localhost:5500",
    "http://localhost:3000",
    "http://localhost:5173",
]

app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Optional rate limiting using slowapi (matches intro to security lecture)
try:
    from slowapi import Limiter, _rate_limit_exceeded_handler
    from slowapi.errors import RateLimitExceeded
    from slowapi.util import get_remote_address

    limiter = Limiter(key_func=get_remote_address, default_limits=["60/minute"])
    app.state.limiter = limiter
    app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)
except ImportError:
    pass


@app.get("/api/health", tags=["System"], summary="Check API health")
def health_check():
    """Simple health check endpoint returning server status."""
    return {"status": "ok", "app": "Amuma Social Media API", "version": "1.0.0"}


# Register modular routers
app.include_router(auth.router)
app.include_router(users.router)
app.include_router(posts.router)

# Serve the Amuma frontend directly from / so one server runs everything cleanly
FRONTEND_DIR = Path(__file__).resolve().parent.parent / "frontend"
if FRONTEND_DIR.exists():
    app.mount("/", StaticFiles(directory=str(FRONTEND_DIR), html=True), name="frontend")
