#!/bin/sh
set -eu

if [ "${RUN_MIGRATIONS:-true}" = "true" ]; then
    echo "Running Alembic database migrations..."
    alembic upgrade head
fi

if [ "${RUN_SEED:-true}" = "true" ]; then
    echo "Seeding initial admin user..."
    python scripts/seed_admin.py
    echo "Seeding services catalog..."
    python scripts/seed_services.py
fi

exec "$@"
