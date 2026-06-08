#!/bin/bash
set -e

BACKUP_DIR="/opt/ai-recruitment-judge/backups/db"
mkdir -p "$BACKUP_DIR"

TIMESTAMP=$(date +%Y%m%d_%H%M%S)
BACKUP_FILE="${BACKUP_DIR}/ai_judge_${TIMESTAMP}.sql"

if [ -f /opt/ai-recruitment-judge/.env ]; then
    source /opt/ai-recruitment-judge/.env
fi

DB_URL="${DATABASE_URL:-postgresql+psycopg://ai_judge:password@localhost:5432/ai_judge}"

# Extract connection info from URL
DB_HOST=$(echo $DB_URL | sed -n 's/.*@\(.*\):.*/\1/p')
DB_PORT=$(echo $DB_URL | sed -n 's/.*:\([0-9]*\)\/.*/\1/p')
DB_NAME=$(echo $DB_URL | sed -n 's/.*\/\([^?]*\).*/\1/p')
DB_USER=$(echo $DB_URL | sed -n 's/.*:\/\/\([^:]*\):.*/\1/p')
DB_PASS=$(echo $DB_URL | sed -n 's/.*:\([^@]*\)@.*/\1/p')

export PGPASSWORD="$DB_PASS"
pg_dump -h "$DB_HOST" -p "$DB_PORT" -U "$DB_USER" -d "$DB_NAME" -F c -f "$BACKUP_FILE"
unset PGPASSWORD

echo "Database backup created: $BACKUP_FILE"

# Keep only last 7 days of backups
find "$BACKUP_DIR" -name "ai_judge_*.sql" -mtime +7 -delete
