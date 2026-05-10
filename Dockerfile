FROM ghcr.io/astral-sh/uv:python3.11-alpine AS base

ENV UV_COMPILE_BYTECODE=1 \
    UV_LINK_MODE=copy \
    UV_PROJECT_ENVIRONMENT=/opt/venv \
    VIRTUAL_ENV=/opt/venv \
    PATH="/opt/venv/bin:$PATH"

FROM base AS deps

RUN apk --no-cache add python3-dev libpq-dev git

COPY pyproject.toml uv.lock ./

RUN --mount=type=cache,target=/root/.cache/uv \
    uv sync --frozen --no-install-project --no-dev

FROM base AS runtime

ARG GUNICORN_WORKERS=2
ARG GUNICORN_TIMEOUT=60
ARG DJANGO_SUPERUSER_USERNAME=admin
ARG DJANGO_SUPERUSER_PASSWORD=admin
ARG DJANGO_SUPERUSER_EMAIL=admin@example.com

ENV USER=user \
    USER_UID=1001 \
    PROJECT_NAME=website \
    DJANGO_BASE_DIR=/usr/src/website \
    GUNICORN_PORT=8000 \
    GUNICORN_WORKERS=$GUNICORN_WORKERS \
    GUNICORN_TIMEOUT=$GUNICORN_TIMEOUT \
    GUNICORN_LOG_LEVEL=info \
    DJANGO_STATIC_ROOT=/var/www/static \
    DJANGO_MEDIA_ROOT=/var/www/media \
    DJANGO_SUPERUSER_USERNAME=$DJANGO_SUPERUSER_USERNAME \
    DJANGO_SUPERUSER_PASSWORD=$DJANGO_SUPERUSER_PASSWORD \
    DJANGO_SUPERUSER_EMAIL=$DJANGO_SUPERUSER_EMAIL

RUN apk add --no-cache \
        su-exec \
        libpq-dev \
        # WeasyPrint runtime dependencies
        ttf-liberation \
        so:libgobject-2.0.so.0 \
        so:libpango-1.0.so.0 \
        so:libharfbuzz.so.0 \
        so:libharfbuzz-subset.so.0 \
        so:libfontconfig.so.1 \
        so:libpangoft2-1.0.so.0 && \
    adduser -s /bin/sh -D -u $USER_UID $USER

COPY --from=deps /opt/venv /opt/venv

WORKDIR $DJANGO_BASE_DIR

COPY docker-entrypoint.sh /
COPY docker-cmd.sh /
COPY celery.sh /
COPY $PROJECT_NAME $DJANGO_BASE_DIR

RUN chmod +x /docker-entrypoint.sh /docker-cmd.sh /celery.sh && \
    mkdir -p $DJANGO_STATIC_ROOT $DJANGO_MEDIA_ROOT && \
    chown -R $USER:$USER $DJANGO_BASE_DIR $DJANGO_STATIC_ROOT $DJANGO_MEDIA_ROOT

ENTRYPOINT ["/docker-entrypoint.sh"]
CMD ["/docker-cmd.sh"]

EXPOSE $GUNICORN_PORT

FROM runtime AS development

FROM node:22-alpine AS frontend-build

WORKDIR /app/frontend

COPY frontend/package.json frontend/package-lock.json ./
RUN npm ci

COPY frontend/ /app/frontend/
COPY website/apps/ /app/website/apps/
COPY website/templates/ /app/website/templates/

RUN npm run build

FROM runtime AS production

COPY --chown=$USER:$USER --from=frontend-build /app/website/static/dist $DJANGO_BASE_DIR/static/dist/
