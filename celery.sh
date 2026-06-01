#!/bin/sh
# vim:sw=4:ts=4:et

if [ "$1" = "--worker" ]; then
  su-exec "$USER" celery -A website worker -l INFO
elif [ "$1" = "--beat" ]; then
  su-exec "$USER" celery -A website beat -l INFO
fi
