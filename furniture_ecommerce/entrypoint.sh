#!/bin/sh
set -e

echo "Waiting for database..."

python -c "
import os
import time

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings')

import django
django.setup()

from django.db import connections
from django.db.utils import OperationalError

for i in range(30):
    try:
        connections['default'].ensure_connection()
        print('Database is ready.')
        break
    except OperationalError as exc:
        print(f'Waiting for database ({i+1}/30): {exc}')
        time.sleep(2)
else:
    raise SystemExit('Database connection timed out.')
"

echo "Running database migrations..."
python manage.py migrate --noinput

echo "Ensuring default furniture categories exist..."
python manage.py seed_default_categories

echo "Collecting static files..."
python manage.py collectstatic --noinput

if [ "${SEED_DEMO_DATA:-false}" = "true" ]; then
    python manage.py seed_furniture_data
fi

echo "Starting Gunicorn..."
exec gunicorn config.wsgi:application \
    --bind 0.0.0.0:8000 \
    --workers "${GUNICORN_WORKERS:-3}" \
    --timeout 120
