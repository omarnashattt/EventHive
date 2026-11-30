# EventHive backend (Flask)

REST API for the EventHive app. Python 3.11+, Flask 3, SQLAlchemy 2, Flask-JWT-Extended, PyMySQL.

## Setup

```bash
cd backend
python -m venv .venv
.venv\Scripts\activate            # macOS/Linux: source .venv/bin/activate
pip install -r requirements-dev.txt
copy .env.example .env            # then edit .env (DB_PASSWORD, secrets, and MYSQL_ROOT_PASSWORD for the next step)
python setup_db.py                # applies database/schema.sql, creates the app user + eventhive_test DB
                                  # afterwards remove MYSQL_ROOT_PASSWORD from .env
python setup_db.py --sample-data   # optional demo accounts, clubs and events
python run.py                     # http://localhost:5000/api
```

The database must exist first. See [`../database/README.md`](../database/README.md).

### Environment variables (`backend/.env`, git-ignored)

| Variable | Purpose | Example |
|---|---|---|
| `DB_HOST`, `DB_PORT`, `DB_NAME` | MySQL location | `localhost`, `3306`, `eventhive` |
| `DB_USER`, `DB_PASSWORD` | MySQL app account | `eventhive_app`, *(secret)* |
| `DATABASE_URL` | Full SQLAlchemy URL; overrides the `DB_*` values | `mysql+pymysql://…` |
| `SECRET_KEY`, `JWT_SECRET_KEY` | Signing keys. Generate with `python -c "import secrets; print(secrets.token_hex(32))"` | *(secret)* |
| `JWT_EXPIRES_HOURS` | Access-token lifetime | `12` |
| `FLASK_HOST`, `FLASK_PORT`, `FLASK_DEBUG` | Dev server | `0.0.0.0`, `5000`, `1` |
| `CORS_ORIGINS` | Allowed origins for Flutter web | `*` |

## Code layout

```
app/
  __init__.py        create_app(): config, extensions, blueprints, error handlers, JWT hooks
  config.py          Config / TestConfig, read from env vars
  extensions.py      db (SQLAlchemy), jwt
  routes/            URL map + access rule per endpoint (public / login / student / organizer)
  controllers/       read the request, call a service, wrap the JSON response
  services/          business rules (ownership, capacity, duplicates, notifications)
  models/            SQLAlchemy models, mirror database/schema.sql
  middleware/auth.py login_required / roles_required decorators
  utils/             response envelope, validators, error classes
tests/               pytest suite (SQLite by default, MySQL via TEST_DATABASE_URL)
setup_db.py          local DB setup (schema, app user, test DB) and --sample-data
run.py               dev server entry point
```

## Security model

- Passwords are hashed with Werkzeug's salted **scrypt** (`generate_password_hash`).
- Login returns a **JWT access token**. The token holds only the user id. The role is loaded from the database on every request, so a client can't upgrade its own role.
- `POST /auth/logout` stores the token's `jti` in `token_blocklist`, and revoked tokens are rejected.
- Exactly two roles exist: `student` and `organizer` (DB `ENUM` plus API validation). The role can't be changed via the API.
- Organizer endpoints check that the event belongs to **the organizer's own club** (`event_service.get_owned_event`). Otherwise they return `403`.
- Input is validated and trimmed in `utils/validators.py`. SQL goes through SQLAlchemy with bound parameters, and `LIKE` wildcards in search terms are escaped.
- Secrets come only from environment variables. `.env` is git-ignored.

## Business rules

| Rule | Where it's enforced |
|---|---|
| One account per email | `users.email UNIQUE` + check in `auth_service.register` |
| One club per organizer | `clubs.organizer_id UNIQUE` |
| No duplicate registration | `UNIQUE (event_id, student_id)` + check in `registration_service.register` → `409` |
| Capacity | Event row locked with `SELECT … FOR UPDATE`, seats counted, then insert → `409 This event is full` |
| No registering for cancelled/started events | `registration_service.register` → `409` |
| Capacity can't drop below current registrations | `event_service.update_event` → `422` |
| Attendance only for registered students, by the owning organizer | `attendance_service.record` |
| Registered students are notified when an event is updated or cancelled | `event_service` → `notifications` |

## API reference

Base URL: `http://<host>:5000/api`. Send `Authorization: Bearer <token>` for everything except register, login and health.

Every response uses one envelope:

```json
{ "success": true,  "message": "Registered for event", "data": { ... } }
{ "success": false, "message": "Validation failed", "errors": { "email": "Invalid email address" } }
```

Status codes: `200` OK, `201` created, `401` missing/invalid/revoked token, `403` wrong role or not your club, `404` not found, `409` conflict (duplicate, full, already cancelled), `422` validation error, `500` unexpected.

### Auth & profile

| Method | Path | Access | Body / notes |
|---|---|---|---|
| POST | `/auth/register` | public | `full_name`, `email`, `password` (≥8), `role` (`student`\|`organizer`), optional `club_name` for organizers → `{token, user}` |
| POST | `/auth/login` | public | `email`, `password` → `{token, user}` |
| POST | `/auth/logout` | login | Revokes the current token |
| GET | `/auth/me` | login | Current user |
| PATCH | `/auth/me` | login | Any of `full_name`, `email`, or `current_password` + `new_password` |

### Clubs

| Method | Path | Access | Notes |
|---|---|---|---|
| GET | `/clubs?q=` | login | List/search clubs |
| GET | `/clubs/<id>` | login | Club profile |
| GET | `/clubs/<id>/events` | login | That club's events (same filters as `/events`) |
| POST | `/clubs` | organizer | `name`, `description`, `contact_email`. Only if the organizer has no club yet |
| GET | `/clubs/me` | organizer | Own club (`404` if none yet) |
| PUT/PATCH | `/clubs/me` | organizer | Update own club |
| GET | `/clubs/me/events` | organizer | All own events, any status, past and future |

### Events

| Method | Path | Access | Notes |
|---|---|---|---|
| GET | `/events` | login | Filters: `q` (title/description/location), `club_id`, `status` (`scheduled` default, `cancelled`, `completed`, `all`), `from`, `to` (ISO-8601), `include_past=true`, `available=true`. Students also get `is_registered` |
| GET | `/events/<id>` | login | Event details |
| POST | `/events` | organizer | `title`, `location`, `start_time`, `end_time` (ISO-8601, UTC or with offset), `capacity`, optional `description` |
| PUT/PATCH | `/events/<id>` | owning organizer | Any subset of the create fields. Notifies registered students |
| PATCH | `/events/<id>/cancel` | owning organizer | Sets status `cancelled`. Notifies registered students |

### Registrations

| Method | Path | Access | Notes |
|---|---|---|---|
| POST | `/events/<id>/register` | student | `409` if already registered, full, cancelled or started |
| DELETE | `/events/<id>/register` | student | Cancel own registration (before the event starts) |
| GET | `/me/registrations?status=` | student | Registration history with event details |
| GET | `/events/<id>/registrations` | owning organizer | Roster with student names/emails |

### Attendance

| Method | Path | Access | Notes |
|---|---|---|---|
| PUT | `/events/<id>/attendance` | owning organizer | `{"records": [{"student_id": 4, "status": "present"}]}`, upserts |
| GET | `/events/<id>/attendance` | owning organizer | Records + `{present, absent, registered}` summary |
| GET | `/me/attendance` | student | Own attendance records |

### Notifications

| Method | Path | Access | Notes |
|---|---|---|---|
| GET | `/notifications?unread=true` | login | Latest 100 + `unread_count` |
| PATCH | `/notifications/<id>/read` | login (owner) | Mark one as read |
| PATCH | `/notifications/read-all` | login | Mark all as read |

### Health

`GET /health` → `{"data": {"database": "ok"}}`, or `503` if MySQL is unreachable.

### Example

```bash
curl -X POST http://localhost:5000/api/auth/login \
  -H "Content-Type: application/json" \
  -d '{"email":"sara@eventhive.test","password":"Password123!"}'

curl -X POST http://localhost:5000/api/events/1/register -H "Authorization: Bearer <token>"
```

## Tests

```bash
pytest                       # in-memory SQLite, no setup needed
flake8 app tests run.py setup_db.py

# Against real MySQL (creates/drops tables in the given database, so use a scratch DB):
set TEST_DATABASE_URL=mysql+pymysql://root:<pw>@localhost:3306/eventhive_test   # PowerShell: $env:TEST_DATABASE_URL="..."
pytest
```

`tests/test_concurrency.py` has 6 students race for one seat, and one student fire 4 simultaneous register requests. It runs only on MySQL, where row locking applies. CI runs the whole suite on both databases. `python setup_db.py` creates `eventhive_test` and gives the app user rights on it, so you can build `TEST_DATABASE_URL` from your `.env` values without using root.
