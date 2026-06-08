#!/bin/bash
set -e

echo "=== AI Recruitment Judge - Deploy Script ==="

APP_DIR="/opt/ai-recruitment-judge"
BACKUP_DIR="${APP_DIR}/backups/$(date +%Y%m%d_%H%M%S)"

# Parse arguments
MODE=${1:-docker}  # docker or bare

if [ "$MODE" = "docker" ]; then
    echo "Deploying with Docker Compose..."
    cd "$APP_DIR"
    docker-compose pull
    docker-compose up -d --remove-orphans
    echo "Docker deployment complete."

elif [ "$MODE" = "bare" ]; then
    echo "Deploying bare-metal..."

    # Backup current version
    echo "Backing up current version..."
    mkdir -p "$BACKUP_DIR"
    cp -r "$APP_DIR/backend" "$BACKUP_DIR/backend" 2>/dev/null || true
    cp -r "$APP_DIR/frontend/dist" "$BACKUP_DIR/frontend-dist" 2>/dev/null || true

    # Build frontend
    echo "Building frontend..."
    cd "$APP_DIR/frontend"
    npm install
    npm run build

    # Install backend dependencies
    echo "Installing backend dependencies..."
    cd "$APP_DIR/backend"
    pip install -e .

    # Run migrations
    echo "Running database migrations..."
    cd "$APP_DIR/backend"
    alembic upgrade head

    # Restart services
    echo "Restarting services..."
    systemctl restart ai-judge-backend
    systemctl restart ai-judge-worker

    echo "Bare-metal deployment complete."
fi

echo ""
echo "=== Deployment Finished ==="
