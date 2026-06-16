-- Generated from backend/data.db.
-- Run this while connected to PostgreSQL database "ai_judge".
-- It syncs users, role/department/leader relationships, and candidate creator ownership.

BEGIN;

-- 1. Users and role-based permission fields.
INSERT INTO users (id, username, hashed_password, display_name, role, department, leader_id, is_active, created_at, updated_at)
VALUES (1, 'admin', '$2b$12$KYlWxb59CKBDpreGDn0ChOC00PQLlofw34xRd9T31RMiII76Nj4De', '管理员', 'superadmin', '管理', NULL, TRUE, '2026-06-05 02:52:50', '2026-06-05 02:52:50')
ON CONFLICT (username) DO UPDATE SET
    hashed_password = EXCLUDED.hashed_password,
    display_name = EXCLUDED.display_name,
    role = EXCLUDED.role,
    department = EXCLUDED.department,
    leader_id = EXCLUDED.leader_id,
    is_active = EXCLUDED.is_active,
    updated_at = EXCLUDED.updated_at;

INSERT INTO users (id, username, hashed_password, display_name, role, department, leader_id, is_active, created_at, updated_at)
VALUES (2, 'sales_lead', '$2b$12$n1THm1lauR.ChgmPMp9rzOEF95SoEAkDwnCK6GzKTABmfd2CPsia6', '销售组长', 'team_leader', '销售', NULL, TRUE, '2026-06-09 01:46:41', '2026-06-09 01:46:41')
ON CONFLICT (username) DO UPDATE SET
    hashed_password = EXCLUDED.hashed_password,
    display_name = EXCLUDED.display_name,
    role = EXCLUDED.role,
    department = EXCLUDED.department,
    leader_id = EXCLUDED.leader_id,
    is_active = EXCLUDED.is_active,
    updated_at = EXCLUDED.updated_at;

INSERT INTO users (id, username, hashed_password, display_name, role, department, leader_id, is_active, created_at, updated_at)
VALUES (3, 'delivery_lead', '$2b$12$DuXrgx9NcF9M8QAFq2LyP.WZrvgzb4vZBtajch0lG4DbvQJ43ANi.', '交付组长', 'team_leader', '交付', NULL, TRUE, '2026-06-09 01:46:41', '2026-06-09 01:46:41')
ON CONFLICT (username) DO UPDATE SET
    hashed_password = EXCLUDED.hashed_password,
    display_name = EXCLUDED.display_name,
    role = EXCLUDED.role,
    department = EXCLUDED.department,
    leader_id = EXCLUDED.leader_id,
    is_active = EXCLUDED.is_active,
    updated_at = EXCLUDED.updated_at;

INSERT INTO users (id, username, hashed_password, display_name, role, department, leader_id, is_active, created_at, updated_at)
VALUES (4, 'dev_lead', '$2b$12$u6tZRYc6Ru9xle7RpdouPu2qg.FexCI6JOU9AFdqc1nhNR8YB8OGC', '研发组长', 'team_leader', '研发', NULL, TRUE, '2026-06-09 01:46:41', '2026-06-09 01:46:41')
ON CONFLICT (username) DO UPDATE SET
    hashed_password = EXCLUDED.hashed_password,
    display_name = EXCLUDED.display_name,
    role = EXCLUDED.role,
    department = EXCLUDED.department,
    leader_id = EXCLUDED.leader_id,
    is_active = EXCLUDED.is_active,
    updated_at = EXCLUDED.updated_at;

INSERT INTO users (id, username, hashed_password, display_name, role, department, leader_id, is_active, created_at, updated_at)
VALUES (5, 'testeng2', '$2b$12$qDn.9fSlq.WiZtY60leHJe4WVHmzZRqhkHFkMqH7LPeHrq0w8s65G', 'testeng2', 'hr', '销售', 2, TRUE, '2026-06-09 01:50:15', '2026-06-09 01:50:15')
ON CONFLICT (username) DO UPDATE SET
    hashed_password = EXCLUDED.hashed_password,
    display_name = EXCLUDED.display_name,
    role = EXCLUDED.role,
    department = EXCLUDED.department,
    leader_id = EXCLUDED.leader_id,
    is_active = EXCLUDED.is_active,
    updated_at = EXCLUDED.updated_at;

INSERT INTO users (id, username, hashed_password, display_name, role, department, leader_id, is_active, created_at, updated_at)
VALUES (6, 'hr_wang', '$2b$12$GME83TCbEGlM5HVhjHoItesn11V3m5RTL1vE8ffz2p2VhNBm1VoIK', '王HR', 'hr', '销售', 2, TRUE, '2026-06-09 01:50:26', '2026-06-09 01:50:26')
ON CONFLICT (username) DO UPDATE SET
    hashed_password = EXCLUDED.hashed_password,
    display_name = EXCLUDED.display_name,
    role = EXCLUDED.role,
    department = EXCLUDED.department,
    leader_id = EXCLUDED.leader_id,
    is_active = EXCLUDED.is_active,
    updated_at = EXCLUDED.updated_at;

INSERT INTO users (id, username, hashed_password, display_name, role, department, leader_id, is_active, created_at, updated_at)
VALUES (7, 'hr_final', '$2b$12$MXqsZ4N05UKKkjqc.7LWdeteooVUz5iPEkfWNGSWOz28xBY6SEsYy', '测试HR', 'hr', '销售', 2, TRUE, '2026-06-09 02:07:30', '2026-06-09 02:07:30')
ON CONFLICT (username) DO UPDATE SET
    hashed_password = EXCLUDED.hashed_password,
    display_name = EXCLUDED.display_name,
    role = EXCLUDED.role,
    department = EXCLUDED.department,
    leader_id = EXCLUDED.leader_id,
    is_active = EXCLUDED.is_active,
    updated_at = EXCLUDED.updated_at;

-- Keep future inserted user ids above the imported ids.
SELECT setval(pg_get_serial_sequence('users', 'id'), COALESCE((SELECT MAX(id) FROM users), 1), true);

-- 2. Candidate ownership used by HR permission filtering.
-- These UPDATEs only take effect if the matching candidates already exist in PostgreSQL.
UPDATE candidates SET creator_id = 1 WHERE id = 1 AND EXISTS (SELECT 1 FROM users WHERE users.id = 1);
UPDATE candidates SET creator_id = 1 WHERE id = 2 AND EXISTS (SELECT 1 FROM users WHERE users.id = 1);
UPDATE candidates SET creator_id = 1 WHERE id = 3 AND EXISTS (SELECT 1 FROM users WHERE users.id = 1);
UPDATE candidates SET creator_id = 1 WHERE id = 4 AND EXISTS (SELECT 1 FROM users WHERE users.id = 1);
UPDATE candidates SET creator_id = 1 WHERE id = 5 AND EXISTS (SELECT 1 FROM users WHERE users.id = 1);
UPDATE candidates SET creator_id = 1 WHERE id = 6 AND EXISTS (SELECT 1 FROM users WHERE users.id = 1);
UPDATE candidates SET creator_id = 1 WHERE id = 7 AND EXISTS (SELECT 1 FROM users WHERE users.id = 1);
UPDATE candidates SET creator_id = 1 WHERE id = 9 AND EXISTS (SELECT 1 FROM users WHERE users.id = 1);
UPDATE candidates SET creator_id = 6 WHERE id = 10 AND EXISTS (SELECT 1 FROM users WHERE users.id = 6);

COMMIT;
