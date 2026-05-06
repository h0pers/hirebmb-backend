#!/bin/sh
# vim:sw=4:ts=4:et

set -e

if [ ${POSTGRES_DB+x} ]; then
  wait-for-it -s "$POSTGRES_HOST:$POSTGRES_PORT" -t 60
fi

exec "$@"
