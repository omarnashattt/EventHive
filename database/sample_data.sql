-- =====================================================================
-- EventHive sample data for local development and the Phase 1 demo.
--
--   mysql -u root -p eventhive < database/sample_data.sql
--   (or: python backend/setup_db.py --sample-data)
--
-- Safe to run more than once: rows that already exist are skipped.
-- Every demo account uses the password  Password123!
-- The hash below is a Werkzeug scrypt hash, the same format the backend
-- creates when a user signs up.
-- Event dates are relative to the moment the script runs (UTC).
-- =====================================================================
USE eventhive;

SET @pw = 'scrypt:32768:8:1$BlEMaZgvzHQARITf$d04351078f0efd09cce867131eb61f099fd8cb484912b51349b328599bb260535d4aa0d7be429d30664cc97c74d6058264f8f6e5220f5743d2b7a2fe2fb44a3d';

-- Accounts (users.email is UNIQUE, so INSERT IGNORE skips existing ones)
INSERT IGNORE INTO users (full_name, email, password_hash, role, created_at) VALUES
  ('Olivia Organizer', 'olivia@eventhive.test', @pw, 'organizer', UTC_TIMESTAMP()),
  ('Omar Organizer',   'omar@eventhive.test',   @pw, 'organizer', UTC_TIMESTAMP()),
  ('Sara Student',     'sara@eventhive.test',   @pw, 'student',   UTC_TIMESTAMP()),
  ('Sam Student',      'sam@eventhive.test',    @pw, 'student',   UTC_TIMESTAMP());

-- Clubs, one per organizer (clubs.name and clubs.organizer_id are UNIQUE)
INSERT IGNORE INTO clubs (name, description, contact_email, organizer_id, created_at, updated_at)
SELECT 'Robotics Club', 'We design, build and race robots every semester.',
       'olivia@eventhive.test', id, UTC_TIMESTAMP(), UTC_TIMESTAMP()
FROM users WHERE email = 'olivia@eventhive.test';

INSERT IGNORE INTO clubs (name, description, contact_email, organizer_id, created_at, updated_at)
SELECT 'Debate Society', 'Weekly debates on current affairs and public speaking practice.',
       'omar@eventhive.test', id, UTC_TIMESTAMP(), UTC_TIMESTAMP()
FROM users WHERE email = 'omar@eventhive.test';

-- Events (skipped if the club already has an event with that title).
-- Robot Sumo Night has capacity 3 on purpose, so the "event full" rule is easy to demo.
INSERT INTO events (club_id, title, description, location, start_time, end_time, capacity, status, created_at, updated_at)
SELECT c.id, 'Intro to Arduino', 'Build your first circuit. Kits provided.', 'Engineering Hall 101',
       DATE_ADD(UTC_DATE(), INTERVAL 2 DAY) + INTERVAL 15 HOUR,
       DATE_ADD(UTC_DATE(), INTERVAL 2 DAY) + INTERVAL 17 HOUR,
       25, 'scheduled', UTC_TIMESTAMP(), UTC_TIMESTAMP()
FROM clubs c
WHERE c.name = 'Robotics Club'
  AND NOT EXISTS (SELECT 1 FROM events e WHERE e.club_id = c.id AND e.title = 'Intro to Arduino');

INSERT INTO events (club_id, title, description, location, start_time, end_time, capacity, status, created_at, updated_at)
SELECT c.id, 'Robot Sumo Night', 'Small capacity on purpose: good for showing the event-full rule.',
       'Student Center Atrium',
       DATE_ADD(UTC_DATE(), INTERVAL 6 DAY) + INTERVAL 15 HOUR,
       DATE_ADD(UTC_DATE(), INTERVAL 6 DAY) + INTERVAL 18 HOUR,
       3, 'scheduled', UTC_TIMESTAMP(), UTC_TIMESTAMP()
FROM clubs c
WHERE c.name = 'Robotics Club'
  AND NOT EXISTS (SELECT 1 FROM events e WHERE e.club_id = c.id AND e.title = 'Robot Sumo Night');

INSERT INTO events (club_id, title, description, location, start_time, end_time, capacity, status, created_at, updated_at)
SELECT c.id, 'Public Speaking Bootcamp', 'Practice short speeches and get feedback.', 'Library Room B',
       DATE_ADD(UTC_DATE(), INTERVAL 4 DAY) + INTERVAL 15 HOUR,
       DATE_ADD(UTC_DATE(), INTERVAL 4 DAY) + INTERVAL 17 HOUR,
       15, 'scheduled', UTC_TIMESTAMP(), UTC_TIMESTAMP()
FROM clubs c
WHERE c.name = 'Debate Society'
  AND NOT EXISTS (SELECT 1 FROM events e WHERE e.club_id = c.id AND e.title = 'Public Speaking Bootcamp');

SELECT
  (SELECT COUNT(*) FROM users)  AS users,
  (SELECT COUNT(*) FROM clubs)  AS clubs,
  (SELECT COUNT(*) FROM events) AS events;
