-- =====================================================================
-- EventHive database schema (MySQL 8.0+)
--
-- Creates the `eventhive` database and all tables. Safe to re-run on an
-- empty database. It does NOT drop anything; use reset.sql for that.
--
-- All DATETIME columns store UTC.
-- =====================================================================

CREATE DATABASE IF NOT EXISTS eventhive
  CHARACTER SET utf8mb4
  COLLATE utf8mb4_unicode_ci;

USE eventhive;

-- ---------------------------------------------------------------------
-- users: every account. Exactly two roles are allowed.
-- ---------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS users (
  id            INT          NOT NULL AUTO_INCREMENT,
  full_name     VARCHAR(120) NOT NULL,
  email         VARCHAR(255) NOT NULL,
  password_hash VARCHAR(255) NOT NULL,
  role          ENUM('student', 'organizer') NOT NULL,
  created_at    DATETIME     NOT NULL DEFAULT CURRENT_TIMESTAMP,
  PRIMARY KEY (id),
  CONSTRAINT uq_users_email UNIQUE (email),
  CONSTRAINT chk_users_full_name CHECK (CHAR_LENGTH(full_name) >= 2)
) ENGINE = InnoDB;

-- ---------------------------------------------------------------------
-- clubs: one club per organizer (organizer_id is UNIQUE).
-- ---------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS clubs (
  id            INT          NOT NULL AUTO_INCREMENT,
  name          VARCHAR(120) NOT NULL,
  description   TEXT         NULL,
  contact_email VARCHAR(255) NULL,
  organizer_id  INT          NOT NULL,
  created_at    DATETIME     NOT NULL DEFAULT CURRENT_TIMESTAMP,
  updated_at    DATETIME     NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
  PRIMARY KEY (id),
  CONSTRAINT uq_clubs_name      UNIQUE (name),
  CONSTRAINT uq_clubs_organizer UNIQUE (organizer_id),
  CONSTRAINT fk_clubs_organizer FOREIGN KEY (organizer_id)
    REFERENCES users (id) ON DELETE CASCADE
) ENGINE = InnoDB;

-- ---------------------------------------------------------------------
-- events: belong to a club. Cancelling sets status, rows are kept.
-- ---------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS events (
  id          INT          NOT NULL AUTO_INCREMENT,
  club_id     INT          NOT NULL,
  title       VARCHAR(150) NOT NULL,
  description TEXT         NULL,
  location    VARCHAR(255) NOT NULL,
  start_time  DATETIME     NOT NULL,
  end_time    DATETIME     NOT NULL,
  capacity    INT          NOT NULL,
  status      ENUM('scheduled', 'cancelled', 'completed') NOT NULL DEFAULT 'scheduled',
  created_at  DATETIME     NOT NULL DEFAULT CURRENT_TIMESTAMP,
  updated_at  DATETIME     NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
  PRIMARY KEY (id),
  CONSTRAINT fk_events_club FOREIGN KEY (club_id)
    REFERENCES clubs (id) ON DELETE CASCADE,
  CONSTRAINT chk_events_capacity   CHECK (capacity > 0),
  CONSTRAINT chk_events_time_order CHECK (end_time > start_time),
  INDEX idx_events_club (club_id),
  INDEX idx_events_status_start (status, start_time)
) ENGINE = InnoDB;

-- ---------------------------------------------------------------------
-- event_registrations: a student's seat at an event.
-- UNIQUE (event_id, student_id) makes duplicate registrations impossible.
-- Cancelling flips status; registering again reuses the same row.
-- ---------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS event_registrations (
  id            INT      NOT NULL AUTO_INCREMENT,
  event_id      INT      NOT NULL,
  student_id    INT      NOT NULL,
  status        ENUM('registered', 'cancelled') NOT NULL DEFAULT 'registered',
  registered_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  cancelled_at  DATETIME NULL,
  PRIMARY KEY (id),
  CONSTRAINT uq_event_registrations_event_student UNIQUE (event_id, student_id),
  CONSTRAINT fk_event_registrations_event FOREIGN KEY (event_id)
    REFERENCES events (id) ON DELETE CASCADE,
  CONSTRAINT fk_event_registrations_student FOREIGN KEY (student_id)
    REFERENCES users (id) ON DELETE CASCADE,
  INDEX idx_event_registrations_student (student_id),
  INDEX idx_event_registrations_event_status (event_id, status)
) ENGINE = InnoDB;

-- ---------------------------------------------------------------------
-- attendance: one record per student per event, set by the organizer.
-- ---------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS attendance (
  id         INT      NOT NULL AUTO_INCREMENT,
  event_id   INT      NOT NULL,
  student_id INT      NOT NULL,
  status     ENUM('present', 'absent') NOT NULL,
  marked_by  INT      NULL,
  marked_at  DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
  PRIMARY KEY (id),
  CONSTRAINT uq_attendance_event_student UNIQUE (event_id, student_id),
  CONSTRAINT fk_attendance_event FOREIGN KEY (event_id)
    REFERENCES events (id) ON DELETE CASCADE,
  CONSTRAINT fk_attendance_student FOREIGN KEY (student_id)
    REFERENCES users (id) ON DELETE CASCADE,
  CONSTRAINT fk_attendance_marked_by FOREIGN KEY (marked_by)
    REFERENCES users (id) ON DELETE SET NULL
) ENGINE = InnoDB;

-- ---------------------------------------------------------------------
-- notifications: in-app messages for a user.
-- ---------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS notifications (
  id         INT           NOT NULL AUTO_INCREMENT,
  user_id    INT           NOT NULL,
  event_id   INT           NULL,
  title      VARCHAR(150)  NOT NULL,
  message    VARCHAR(1000) NOT NULL,
  is_read    BOOLEAN       NOT NULL DEFAULT FALSE,
  created_at DATETIME      NOT NULL DEFAULT CURRENT_TIMESTAMP,
  PRIMARY KEY (id),
  CONSTRAINT fk_notifications_user FOREIGN KEY (user_id)
    REFERENCES users (id) ON DELETE CASCADE,
  CONSTRAINT fk_notifications_event FOREIGN KEY (event_id)
    REFERENCES events (id) ON DELETE SET NULL,
  INDEX idx_notifications_user_read (user_id, is_read)
) ENGINE = InnoDB;

-- ---------------------------------------------------------------------
-- token_blocklist: JWTs revoked by logout (looked up by jti).
-- ---------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS token_blocklist (
  id         INT         NOT NULL AUTO_INCREMENT,
  jti        VARCHAR(36) NOT NULL,
  user_id    INT         NOT NULL,
  expires_at DATETIME    NOT NULL,
  revoked_at DATETIME    NOT NULL DEFAULT CURRENT_TIMESTAMP,
  PRIMARY KEY (id),
  CONSTRAINT uq_token_blocklist_jti UNIQUE (jti),
  CONSTRAINT fk_token_blocklist_user FOREIGN KEY (user_id)
    REFERENCES users (id) ON DELETE CASCADE
) ENGINE = InnoDB;
