-- Run this while connected as a PostgreSQL superuser, usually user "postgres",
-- against the default "postgres" database.
--
-- This script creates the application database and owner role expected by:
-- DATABASE_URL=postgresql+psycopg://ai_judge:123456@192.168.100.128:5432/ai_judge

CREATE USER ai_judge WITH PASSWORD '123456';

CREATE DATABASE ai_judge
    OWNER ai_judge
    ENCODING 'UTF8'
    TEMPLATE template0;

GRANT ALL PRIVILEGES ON DATABASE ai_judge TO ai_judge;
