# EventHive database (MySQL 8)

## Files

| File | What it does |
|---|---|
| `schema.sql` | Creates the `eventhive` database and all tables. Idempotent (`IF NOT EXISTS`) and never drops anything |
| `create_app_user.sql` | Creates the least-privilege `eventhive_app` account used by Flask. Edit the password before running |
| `sample_data.sql` | Demo accounts (password `Password123!`), 2 clubs and 3 upcoming events. Idempotent, safe to re-run |
| `tests/constraint_checks.sql` | Tries to insert invalid data and fails loudly if any rule is not enforced. Cleans up after itself |

`sample_data.sql` loads demo accounts, clubs and events (`python backend/setup_db.py --sample-data`, or run it in MySQL directly). Its password hashes are real Werkzeug scrypt hashes, so the demo accounts log in like normal sign-ups.

## Setup

```bash
mysql -u root -p < database/schema.sql
mysql -u root -p < database/create_app_user.sql      # after replacing CHANGE_ME_STRONG_PASSWORD
mysql -u root -p eventhive < database/tests/constraint_checks.sql   # optional check
```

On Windows, `mysql.exe` is in `C:\Program Files\MySQL\MySQL Server 8.0\bin\`. You can also open each script in **MySQL Workbench** and run it there (File → Open SQL Script → ⚡).

To start over, drop the database yourself (`DROP DATABASE eventhive;`) and rerun `schema.sql`. No script does this for you.

## Schema

```
users 1──0..1 clubs 1──* events 1──* event_registrations *──1 users (students)
                                 1──* attendance          *──1 users (students)
users 1──* notifications *──0..1 events
users 1──* token_blocklist
```

### `users`
| Column | Type | Notes |
|---|---|---|
| id | INT PK AI | |
| full_name | VARCHAR(120) | ≥ 2 chars (CHECK) |
| email | VARCHAR(255) | **UNIQUE** |
| password_hash | VARCHAR(255) | scrypt hash, never plain text |
| role | ENUM('student','organizer') | exactly two roles |
| created_at | DATETIME | UTC |

### `clubs`
| Column | Type | Notes |
|---|---|---|
| id | INT PK AI | |
| name | VARCHAR(120) | **UNIQUE** |
| description | TEXT | nullable |
| contact_email | VARCHAR(255) | nullable |
| organizer_id | INT FK → users.id | **UNIQUE**: one club per organizer. `ON DELETE CASCADE` |
| created_at / updated_at | DATETIME | |

### `events`
| Column | Type | Notes |
|---|---|---|
| id | INT PK AI | |
| club_id | INT FK → clubs.id | `ON DELETE CASCADE`, indexed |
| title | VARCHAR(150) | |
| description | TEXT | nullable |
| location | VARCHAR(255) | |
| start_time / end_time | DATETIME | UTC. CHECK `end_time > start_time` |
| capacity | INT | CHECK `capacity > 0` |
| status | ENUM('scheduled','cancelled','completed') | cancelling keeps the row |
| created_at / updated_at | DATETIME | |

Index `(status, start_time)` serves the default "upcoming scheduled events" listing.

### `event_registrations`
| Column | Type | Notes |
|---|---|---|
| id | INT PK AI | |
| event_id | INT FK → events.id | `ON DELETE CASCADE` |
| student_id | INT FK → users.id | `ON DELETE CASCADE`, indexed |
| status | ENUM('registered','cancelled') | |
| registered_at / cancelled_at | DATETIME | |

**UNIQUE (event_id, student_id)** makes duplicate registrations impossible. Cancelling sets `status='cancelled'`, and registering again reuses the same row, so registration history is kept. Index `(event_id, status)` speeds up seat counting.

### `attendance`
| Column | Type | Notes |
|---|---|---|
| id | INT PK AI | |
| event_id | INT FK → events.id | `ON DELETE CASCADE` |
| student_id | INT FK → users.id | `ON DELETE CASCADE` |
| status | ENUM('present','absent') | |
| marked_by | INT FK → users.id | organizer who marked it, `ON DELETE SET NULL` |
| marked_at | DATETIME | |

**UNIQUE (event_id, student_id)**: one record per student per event, updated in place.

### `notifications`
| Column | Type | Notes |
|---|---|---|
| id | INT PK AI | |
| user_id | INT FK → users.id | `ON DELETE CASCADE` |
| event_id | INT FK → events.id | nullable, `ON DELETE SET NULL` |
| title | VARCHAR(150) | |
| message | VARCHAR(1000) | |
| is_read | BOOLEAN | index `(user_id, is_read)` for the unread badge |
| created_at | DATETIME | |

### `token_blocklist`
Stores the `jti` of JWTs revoked by logout (`jti` UNIQUE, `expires_at` so old rows can be purged).

## Transactions and capacity

When a student registers, the backend runs one transaction:

1. `SELECT … FROM events WHERE id = ? FOR UPDATE`: locks the event row, so concurrent registrations for the same event wait their turn.
2. Count `registered` rows with a **locking read** (`SELECT COUNT(*) … FOR UPDATE`) and compare with `capacity`. A plain `SELECT` is not enough. Under InnoDB's default REPEATABLE READ it reads the snapshot taken at the transaction's first query and misses seats committed meanwhile. The MySQL test run caught exactly this, with 6 of 6 racers getting a 1-seat event.
3. Insert (or reactivate) the registration, add a notification, `COMMIT`.

If two requests still collide on the same student, the UNIQUE constraint rejects the second one and the API returns `409`.

## Change log

| Date | Change |
|---|---|
| 2026-11-29 | Initial schema: users, clubs, events, event_registrations, attendance, notifications, token_blocklist |

Record every schema change here, and update `backend/app/models/` in the same pull request.
