#!/bin/bash
set -e

echo "=== AI Recruitment Judge - Server Initialization ==="

# Check OS
if [ -f /etc/os-release ]; then
    . /etc/os-release
    echo "OS: $PRETTY_NAME"
fi

# Create directories
echo "Creating directories..."
mkdir -p /opt/ai-recruitment-judge/{backend,frontend,deploy,storage/{uploads,reports,logs}}
mkdir -p /opt/ai-recruitment-judge/deploy/{nginx,systemd,scripts}

# Install system dependencies
echo "Installing system dependencies..."
if command -v apt-get &> /dev/null; then
    apt-get update
    apt-get install -y python3 python3-pip python3-venv postgresql-client redis-tools nginx
elif command -v yum &> /dev/null; then
    yum install -y python3 python3-pip postgresql redis nginx
fi

# Create user
echo "Creating ai_judge user..."
id -u ai_judge &>/dev/null || useradd -r -s /bin/false -d /opt/ai-recruitment-judge ai_judge

# Set permissions
chown -R ai_judge:ai_judge /opt/ai-recruitment-judge
chmod 755 /opt/ai-recruitment-judge/storage/uploads

# Copy configuration
if [ ! -f /opt/ai-recruitment-judge/.env ]; then
    cp /opt/ai-recruitment-judge/.env.example /opt/ai-recruitment-judge/.env
    echo "Please edit /opt/ai-recruitment-judge/.env with your settings"
fi

echo "=== Initialization Complete ==="
echo ""
echo "Next steps:"
echo "  1. Edit /opt/ai-recruitment-judge/.env with your settings"
echo "  2. Run database migrations: cd /opt/ai-recruitment-judge/backend && alembic upgrade head"
echo "  3. Start backend: systemctl start ai-judge-backend"
echo "  4. Start worker: systemctl start ai-judge-worker"
echo "  5. Configure nginx: cp deploy/nginx/ai-judge.conf /etc/nginx/conf.d/"
