-- =====================================================================
-- Creates a least-privilege MySQL account for the Flask backend.
-- Run ONCE as root, after schema.sql, replacing the placeholder password:
--
--   mysql -u root -p < database/create_app_user.sql
--
-- Put the same password in backend/.env (DB_PASSWORD). Do not commit it.
-- =====================================================================
CREATE USER IF NOT EXISTS 'eventhive_app'@'localhost' IDENTIFIED BY 'CHANGE_ME_STRONG_PASSWORD';

-- Day-to-day data access only: no DROP, ALTER or GRANT.
GRANT SELECT, INSERT, UPDATE, DELETE ON eventhive.* TO 'eventhive_app'@'localhost';
FLUSH PRIVILEGES;
