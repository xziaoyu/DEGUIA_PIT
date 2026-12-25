# Amuma — Full-Stack Social Media App (FastAPI)

Continuation of the **Amuma** midterm project (*care and nurture* in Bisaya), upgrading the Vanilla JS frontend into a full-stack app with **FastAPI**, **SQLModel (SQLite)**, **Authentication**, **Authorization**, and **interactive API Documentation**.

Created by **Jason Ray J. de Guia** (BSDS 3B).

## Project Structure

```text
amuma_project/
├── backend/
│   ├── main.py              # FastAPI app, lifespan, OpenAPI docs, CORS, rate limit, static frontend mount
│   ├── database.py          # SQLModel SQLite engine & session dependency
│   ├── models.py            # Database tables: User, Post, PostLike, Comment
│   ├── schemas.py           # Pydantic request/response schemas (never exposes password hashes)
│   ├── security.py          # Salted PBKDF2-SHA256 hashing, HS256 JWT tokens, auth/role dependencies
│   ├── seed.py              # Seeds demo accounts and the 3 original Amuma posts
│   └── routers/
│       ├── auth.py          # /auth/register, /auth/login, /auth/token, /auth/me
│       ├── users.py         # /users/me (GET/PUT), /users/{user_id} (public)
│       └── posts.py         # /posts CRUD, /like toggle, /comments create/delete
├── frontend/
│   ├── index.html           # Main feed (guest-friendly, auth-aware composer)
│   ├── pages/               # login.html, signup.html, profile.html, about.html
│   ├── src/css/style.css    # Original Amuma theme + auth button styles
│   ├── src/js/api.js        # Fetch wrapper with Authorization: Bearer <token>
│   ├── src/js/main.js       # Connected page controller
│   └── assets/img/          # Original bundled Amuma illustrations
├── requirements.txt
└── README.md
```

## Quick Start

1. **Install dependencies** (recommended inside a virtual environment):
   ```bash
   python -m venv .venv
   # Windows: .venv\Scripts\activate
   # macOS/Linux: source .venv/bin/activate
   pip install -r requirements.txt
   ```

2. **Run the server** (from the `amuma_project/` root folder):
   ```bash
   uvicorn backend.main:app --reload
   ```

3. **Open in your browser**:
   - **App (Frontend):** `http://127.0.0.1:8000`
   - **Swagger UI Docs:** `http://127.0.0.1:8000/docs`
   - **ReDoc Docs:** `http://127.0.0.1:8000/redoc`

> Note: On first startup, `lifespan` automatically creates `amuma.db` and seeds the demo accounts and sample posts (George Bugwak, Bossing, Jason).

## Seeded Demo Accounts

| Role | Display Name | Email | Password |
| --- | --- | --- | --- |
| `user` | Jason | `jason@amuma.local` | `JasonPass123!` |
| `user` | George Bugwak | `george@amuma.local` | `GeorgePass123!` |
| `user` | Bossing | `bossing@amuma.local` | `BossingPass123!` |
| `admin` | Amuma Admin | `admin@amuma.local` | `AdminPass123!` |

## Authentication & Authorization

- **Password hashing:** Plaintext passwords are never stored. `security.py` uses per-user random salted **PBKDF2-HMAC-SHA256** (100,000 iterations) with constant-time verification (`hmac.compare_digest`).
- **Authentication (JWT):** Login/signup issues a signed **HS256 JWT** access token containing `sub` (user ID), `role`, `iat`, and `exp`.
  - Send it in the header: `Authorization: Bearer <your_token>`
  - In **Swagger UI (`/docs`)**, click the **Authorize** button and enter the email in `username` plus the password.
- **Authorization rules:**
  - `401 Unauthorized` — missing, invalid, or expired token on protected routes.
  - `403 Forbidden` — authenticated user tries to **edit or delete another user's post or comment** without the `admin` role.
  - **Admin override:** `admin@amuma.local` can moderate (edit/delete) any post or comment.

## API Endpoints

| Group | Method & Path | Auth | Authorization | Description |
| --- | --- | --- | --- | --- |
| Auth | `POST /auth/register` | Public | None | Register a new `user` account + return JWT |
| Auth | `POST /auth/login` | Public | Valid credentials | JSON login + return JWT |
| Auth | `POST /auth/token` | Public | Valid credentials | OAuth2 form login for Swagger **Authorize** |
| Auth | `GET /auth/me` | Required | Logged-in user | Get current user profile |
| Users | `GET /users/me` | Required | Logged-in user | Get own profile + email + post count |
| Users | `PUT /users/me` | Required | Own account | Update display name and bio |
| Users | `GET /users/{user_id}` | Public | None | View public profile (no email/password) |
| Posts | `GET /posts` | Optional | Public feed | List posts (`?mine=true` requires login) |
| Posts | `GET /posts/{post_id}` | Optional | Public | Get a single post with comments |
| Posts | `POST /posts` | Required | Logged-in user | Create a new post (`201 Created`) |
| Posts | `PUT /posts/{post_id}` | Required | **Owner or `admin`** | Edit post (`403` otherwise) |
| Posts | `DELETE /posts/{post_id}` | Required | **Owner or `admin`** | Delete post + likes/comments (`204`) |
| Posts | `POST /posts/{post_id}/like` | Required | Logged-in user | Toggle like on a post |
| Posts | `POST /posts/{post_id}/comments` | Required | Logged-in user | Add comment (`201 Created`) |
| Posts | `DELETE /posts/{post_id}/comments/{comment_id}` | Required | **Owner or `admin`** | Delete comment (`204`, `403` otherwise) |
| System | `GET /api/health` | Public | None | Health check |

## Security Notes

- For production deployment, set `AMUMA_SECRET_KEY` as an environment variable instead of relying on the local development default.
- CORS is configured for local origins (`8000`, `5500`, `3000`, `5173`).
- Optional rate limiting (`60/minute` per IP) activates automatically when `slowapi` is installed.
- Frontend renders all user-supplied text via `textContent` to prevent XSS.
