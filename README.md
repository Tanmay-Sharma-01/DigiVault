# Digital Vault Security System

A full-stack secure notes vault: register, log in, and manage encrypted secret notes with account lockout, session timeouts, and user data isolation.

## Quick start

```bash
pip install -r backend/requirements.txt
python backend/app.py
```

Open **http://localhost:5000/** in your browser.

The Flask server serves the frontend and API from the same origin. You can also open `frontend/index.html` directly; in that case the UI calls `http://localhost:5000/api`.

On first run, the app creates `data/users.json`, `data/sessions.json`, and `data/secret.key` locally. These files are gitignored and must not be committed.

## Features

- User registration with password strength validation
- Secure login with bcrypt password hashing
- Account lock after 3 failed login attempts (unlocks after 5 minutes)
- 2-minute inactivity session timeout
- Add, view, delete, and search notes
- Fernet encryption for note content at rest
- Export notes to JSON
- Per-user data isolation (users only see their own notes)

## Project structure

```
DigiVault/
├── backend/
│   ├── app.py           # Flask API + serves frontend
│   ├── auth.py          # Password rules, hashing, strength
│   ├── encryption.py    # Fernet encrypt/decrypt for notes
│   ├── sessions.py      # Session tokens and timeout logic
│   ├── storage.py       # JSON file persistence
│   └── requirements.txt
├── frontend/
│   └── index.html       # Single-page UI (HTML, CSS, JS)
├── data/                # Runtime storage (gitignored)
│   ├── users.json
│   ├── sessions.json
│   └── secret.key
└── README.md
```

## Application workflow

### 1. Startup

| Step | File | What happens |
|------|------|--------------|
| Server starts | `backend/app.py` | Flask app loads; CORS enabled; `GET /` serves `frontend/index.html` |
| Encryption ready | `backend/encryption.py` | Loads or generates `data/secret.key` (Fernet key) |
| Storage ready | `backend/storage.py` | Creates `data/users.json` and `data/sessions.json` if missing |

### 2. Registration

| Step | File | What happens |
|------|------|--------------|
| User fills form | `frontend/index.html` | Register tab; live strength meter calls API |
| Strength check | `backend/app.py` → `auth.py` | `POST /api/password-strength` returns weak/medium/strong |
| Submit | `frontend/index.html` | `POST /api/register` with username + password |
| Validate | `backend/app.py` → `auth.py` | Username alphanumeric; password must meet rules |
| Store user | `backend/app.py` → `storage.py` | bcrypt hash saved to `data/users.json`; empty `notes` array |

**Password rules:** min 8 chars, uppercase, lowercase, number, special character.

### 3. Login

| Step | File | What happens |
|------|------|--------------|
| Submit credentials | `frontend/index.html` | `POST /api/login` |
| Check lock | `backend/app.py` | If `locked_until` > now → 403 with countdown |
| Verify password | `backend/auth.py` | bcrypt compare; on failure increment `failed_attempts` |
| Lock account | `backend/app.py` | After 3 failures set `locked_until` (5 min) |
| Create session | `backend/sessions.py` | UUID token stored in `data/sessions.json` |
| Enter vault | `frontend/index.html` | Hide auth screen, show vault, start timer, load notes |

### 4. Vault (authenticated)

All protected routes require header: `X-Session-Token: <token>`.

| Action | Frontend | API | Backend files |
|--------|----------|-----|---------------|
| View notes | `loadNotes()` | `GET /api/notes` | `app.py` → `sessions.py` → `storage.py` → `encryption.py` (decrypt) |
| Add note | `addNote()` | `POST /api/notes` | Encrypt content, append to user's notes in `users.json` |
| Delete note | `deleteNote()` | `DELETE /api/notes/<id>` | Filter note by id for current user only |
| Search | `searchNotes()` | `GET /api/notes/search?q=` | Match title (case-insensitive), decrypt matches |
| Export | `exportNotes()` | `GET /api/notes/export` | Returns username, timestamp, notes (encrypted content) |
| Session ping | `startSessionTimer()` | `GET /api/session/ping` | Refreshes `last_active`; returns seconds remaining |
| Logout | `logout()` | `POST /api/logout` | Removes token from `data/sessions.json` |

### 5. Session timeout

| Step | File | What happens |
|------|------|--------------|
| Inactivity | `backend/sessions.py` | No API call for 120s → `validate_session` returns null |
| Frontend timer | `frontend/index.html` | Countdown; pings every 10s; at 0 calls `handleTimeout()` |
| Expired request | `backend/app.py` | Returns `401` with `{ "timeout": true }` |
| Reset UI | `frontend/index.html` | Clears token, shows login screen |

## API reference

| Method | Endpoint | Auth | Description |
|--------|----------|------|-------------|
| `GET` | `/` | No | Serve frontend |
| `POST` | `/api/password-strength` | No | Password strength label |
| `POST` | `/api/register` | No | Create account |
| `POST` | `/api/login` | No | Login; returns `token` + `username` |
| `POST` | `/api/logout` | Yes | End session |
| `GET` | `/api/session/ping` | Yes | Remaining session seconds |
| `GET` | `/api/notes` | Yes | List decrypted notes |
| `POST` | `/api/notes` | Yes | Add note |
| `DELETE` | `/api/notes/<id>` | Yes | Delete note |
| `GET` | `/api/notes/search?q=` | Yes | Search by title |
| `GET` | `/api/notes/export` | Yes | Export JSON |

## Data model

**User** (`data/users.json`):

```json
{
  "username": {
    "password_hash": "<bcrypt>",
    "failed_attempts": 0,
    "locked_until": 0,
    "notes": []
  }
}
```

**Note** (inside user):

```json
{
  "id": "<uuid>",
  "title": "plain text",
  "content": "<fernet-encrypted>",
  "created_at": "<iso timestamp>"
}
```

**Session** (`data/sessions.json`):

```json
{
  "<token>": {
    "username": "<username>",
    "last_active": 1719331200.0
  }
}
```

## Security notes

- Passwords are hashed with bcrypt; never stored in plain text.
- Note bodies are encrypted with Fernet (`data/secret.key`). Keep this key private.
- `data/users.json`, `data/sessions.json`, and `data/secret.key` are excluded from git.
- This is a learning/demo project; use a real database and HTTPS in production.

## Tech stack

- **Backend:** Python, Flask, bcrypt, cryptography (Fernet), flask-cors
- **Frontend:** HTML, CSS, vanilla JavaScript
- **Storage:** JSON files on disk
