#!/bin/sh
set -e

# Keep the schema in sync even when the container is started by hand.
# Set RUN_MIGRATIONS=false to skip it (e.g. to open a shell without a database).
if [ "${RUN_MIGRATIONS:-true}" = "true" ]; then
    python manage.py migrate --noinput
fi

exec "$@"
