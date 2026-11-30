-- =====================================================================
-- Verifies that schema.sql enforces integrity rules at the database level.
-- Each bad statement must FAIL; if any succeeds the script aborts with an
-- error naming the rule. Test rows are removed at the end.
--
-- Run:  mysql -u root -p eventhive < database/tests/constraint_checks.sql
-- =====================================================================
USE eventhive;

DROP PROCEDURE IF EXISTS expect_error;
DELIMITER $$
CREATE PROCEDURE expect_error(IN stmt TEXT, IN rule_name VARCHAR(120))
BEGIN
  DECLARE failed INT DEFAULT 0;
  -- Strict mode reports a bad ENUM value as error 1265 with SQLSTATE 01000,
  -- which MySQL classes as a warning, so catch both.
  DECLARE CONTINUE HANDLER FOR SQLEXCEPTION, SQLWARNING SET failed = 1;
  SET @sql_text = stmt;
  PREPARE s FROM @sql_text;
  EXECUTE s;
  DEALLOCATE PREPARE s;
  IF failed = 0 THEN
    SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = rule_name;
  END IF;
END$$
DELIMITER ;

-- Leftovers from an interrupted earlier run
DELETE FROM users WHERE email LIKE '%@constraint.test';

-- Valid fixture rows
INSERT INTO users (full_name, email, password_hash, role) VALUES
  ('Check Organizer', 'org@constraint.test', 'x', 'organizer'),
  ('Check Student',   'stu@constraint.test', 'x', 'student');
SET @org = (SELECT id FROM users WHERE email = 'org@constraint.test');
SET @stu = (SELECT id FROM users WHERE email = 'stu@constraint.test');
INSERT INTO clubs (name, organizer_id) VALUES ('Constraint Club', @org);
SET @club = LAST_INSERT_ID();
INSERT INTO events (club_id, title, location, start_time, end_time, capacity)
  VALUES (@club, 'Check Event', 'Room 1', '2030-01-01 10:00:00', '2030-01-01 12:00:00', 10);
SET @event = LAST_INSERT_ID();
INSERT INTO event_registrations (event_id, student_id) VALUES (@event, @stu);

-- Rules that must hold
CALL expect_error(
  "INSERT INTO users (full_name, email, password_hash, role) VALUES ('Dup', 'stu@constraint.test', 'x', 'student')",
  'users.email must be unique');
CALL expect_error(
  "INSERT INTO users (full_name, email, password_hash, role) VALUES ('Bad Role', 'admin@constraint.test', 'x', 'admin')",
  'users.role only allows student/organizer');
CALL expect_error(
  CONCAT("INSERT INTO clubs (name, organizer_id) VALUES ('Second Club', ", @org, ")"),
  'an organizer can only own one club');
CALL expect_error(
  "INSERT INTO clubs (name, organizer_id) VALUES ('Orphan Club', 999999999)",
  'clubs.organizer_id must reference users');
CALL expect_error(
  CONCAT("INSERT INTO events (club_id, title, location, start_time, end_time, capacity) VALUES (",
         @club, ", 'Zero', 'Room', '2030-01-01 10:00:00', '2030-01-01 12:00:00', 0)"),
  'events.capacity must be > 0');
CALL expect_error(
  CONCAT("INSERT INTO events (club_id, title, location, start_time, end_time, capacity) VALUES (",
         @club, ", 'Backwards', 'Room', '2030-01-01 12:00:00', '2030-01-01 10:00:00', 5)"),
  'events.end_time must be after start_time');
CALL expect_error(
  CONCAT("INSERT INTO event_registrations (event_id, student_id) VALUES (", @event, ", ", @stu, ")"),
  'a student can only register once per event');
CALL expect_error(
  CONCAT("INSERT INTO event_registrations (event_id, student_id) VALUES (999999999, ", @stu, ")"),
  'event_registrations.event_id must reference events');
CALL expect_error(
  CONCAT("INSERT INTO attendance (event_id, student_id, status) VALUES (", @event, ", ", @stu, ", 'late')"),
  'attendance.status only allows present/absent');

-- Cascades: deleting the organizer removes the club, its events and registrations.
DELETE FROM users WHERE email = 'org@constraint.test';
SELECT IF(COUNT(*) = 0, 'ok', 'FAIL') INTO @cascade FROM event_registrations WHERE event_id = @event;
DELETE FROM users WHERE email LIKE '%@constraint.test';
DROP PROCEDURE expect_error;

SELECT IF(@cascade = 'ok', 'All constraint checks passed', 'Cascade delete check FAILED') AS result;
