#!/bin/sh
set -e

echo "Waiting for database..."
python -c "
import os, time, psycopg
host = os.environ.get('POSTGRES_HOST', 'db')
port = int(os.environ.get('POSTGRES_PORT', '5432'))
user = os.environ.get('POSTGRES_USER', 'postgres')
password = os.environ.get('POSTGRES_PASSWORD', 'postgres')
dbname = os.environ.get('POSTGRES_DB', 'furniture_ecommerce')
for i in range(30):
    try:
        with psycopg.connect(host=host, port=port, user=user, password=password, dbname=dbname):
            print('Database is ready.')
            break
    except Exception as exc:
        print(f'Waiting for DB ({i+1}/30): {exc}')
        time.sleep(2)
else:
    raise SystemExit('Database connection timed out.')
"

python manage.py migrate --noinput
python manage.py collectstatic --noinput

if [ "${SEED_DEMO_DATA:-false}" = "true" ]; then
    python manage.py seed_furniture_data
fi

exec gunicorn config.wsgi:application \
    --bind 0.0.0.0:8000 \
    --workers "${GUNICORN_WORKERS:-3}" \
    --timeout 120
