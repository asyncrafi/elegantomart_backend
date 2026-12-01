#!/bin/bash
set -o pipefail
set -o nounset

wait_for_db() {
    echo "⏰ Waiting for PostgreSQL database to be ready..."
    max_attempts=30
    attempt=1
    
    while [ $attempt -le $max_attempts ]; do
        if python manage.py check --database default > /dev/null 2>&1; then
            echo "✅ Database is ready and reachable!"
            break
        else
            echo "⏳ Attempt $attempt/$max_attempts - waiting for DB..."
            sleep 2
            attempt=$((attempt + 1))
        fi
        
        if [ $attempt -gt $max_attempts ]; then
            echo "❌ Database timeout after $max_attempts attempts"
            exit 1
        fi
    done
}

# If we are starting the web server or running a default command
if [ "${1:-}" = "python" ] || [ "${1:-}" = "gunicorn" ] || [ "${1:-}" = "uvicorn" ] || [ $# -eq 0 ]; then
    wait_for_db
    echo "📦 Applying database migrations..."
    python manage.py migrate --noinput
    echo "🎨 Collecting static files..."
    python manage.py collectstatic --noinput || echo "Static collection completed."
fi

if [ $# -eq 0 ]; then
    echo "🚀 Starting default server..."
    exec python manage.py runserver 0.0.0.0:8000
else
    echo "🚀 Starting: $@"
    exec "$@"
fi
