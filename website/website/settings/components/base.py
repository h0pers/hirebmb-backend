"""
Base Django settings - shared configuration across all environments.
"""

from website.settings import BASE_DIR, env

# Application definition

INSTALLED_APPS = [
    "django.contrib.admin",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",
    "django.contrib.postgres",
    "django.contrib.sites",
    "django.contrib.sitemaps",
    # Custom apps
    "apps.core",
    "apps.authentication",
    "apps.tracker",
    "apps.payments",
    "apps.ai",
    "apps.cms",
    # Wagtail
    "wagtail.contrib.forms",
    "wagtail.contrib.redirects",
    "wagtail.embeds",
    "wagtail.sites",
    "wagtail.users",
    "wagtail.snippets",
    "wagtail.documents",
    "wagtail.images",
    "wagtail.search",
    "wagtail.admin",
    "wagtail",
    "modelcluster",
    "taggit",
    # Third party apps
    "django_celery_beat",
    "cachalot",
    "storages",
    "adrf",
    "rest_framework",
    "rest_framework_simplejwt.token_blacklist",
    "django_filters",
    "allauth",  # Required for social auth
    "allauth.account",  # Required for social auth
    "allauth.socialaccount",
    "allauth.socialaccount.providers.google",
    "auth_kit",
    "auth_kit.social",
    "drf_spectacular",
    "ordered_model",
    "django_vite",
    "djmoney",
]

MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
    # django-allauth middleware
    "allauth.account.middleware.AccountMiddleware",
    # Wagtail
    "wagtail.contrib.redirects.middleware.RedirectMiddleware",
]

ROOT_URLCONF = "website.urls"

TEMPLATES = [
    {
        "BACKEND": "django.template.backends.django.DjangoTemplates",
        "DIRS": [BASE_DIR / "templates"],
        "APP_DIRS": True,
        "OPTIONS": {
            "context_processors": [
                "django.template.context_processors.debug",
                "django.template.context_processors.request",
                "django.contrib.auth.context_processors.auth",
                "django.contrib.messages.context_processors.messages",
            ],
        },
    },
]

WSGI_APPLICATION = "website.wsgi.application"
ASGI_APPLICATION = "website.asgi.application"


# Password validation
# https://docs.djangoproject.com/en/4.2/ref/settings/#auth-password-validators

AUTH_PASSWORD_VALIDATORS = [
    {
        "NAME": "django.contrib.auth.password_validation.UserAttributeSimilarityValidator",
    },
    {
        "NAME": "django.contrib.auth.password_validation.MinimumLengthValidator",
    },
    {
        "NAME": "django.contrib.auth.password_validation.CommonPasswordValidator",
    },
    {
        "NAME": "django.contrib.auth.password_validation.NumericPasswordValidator",
    },
]

AUTHENTICATION_BACKENDS = [
    # Needed to login by username in Django admin, regardless of `allauth`
    "django.contrib.auth.backends.ModelBackend",
    # `allauth` specific authentication methods, such as login by email
    "allauth.account.auth_backends.AuthenticationBackend",
    # Contributes perms from user.plan.permissions to has_perm
    "apps.payments.backends.PlanPermissionsBackend",
]


# Internationalization
# https://docs.djangoproject.com/en/4.2/topics/i18n/

LANGUAGE_CODE = env.str("DJANGO_LANGUAGE_CODE", default="en-us")

TIME_ZONE = env.str("DJANGO_TIME_ZONE", default="UTC")

USE_I18N = True

USE_TZ = True


# Static files (CSS, JavaScript, Images)
# https://docs.djangoproject.com/en/4.2/howto/static-files/

STATIC_URL = "static/"
STATIC_ROOT = env.str("DJANGO_STATIC_ROOT", default=None)

STATICFILES_DIRS = [BASE_DIR / "static"]

# Media files
MEDIA_ROOT = env.str("DJANGO_MEDIA_ROOT", default="")
MEDIA_URL = env.str("DJANGO_MEDIA_URL", default="media/")


# Default primary key field type
# https://docs.djangoproject.com/en/4.2/ref/settings/#default-auto-field

DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"

SITE_ID = 1

FRONTEND_BASE_URL = env.str("FRONTEND_BASE_URL", default="http://localhost")

# django-taggit
TAGGIT_CASE_INSENSITIVE = True

# Wagtail
WAGTAIL_SITE_NAME = "hirebmb"
WAGTAILADMIN_BASE_URL = FRONTEND_BASE_URL
WAGTAIL_USER_CREATION_FORM = "apps.authentication.wagtail_forms.WagtailUserCreationForm"
WAGTAIL_USER_EDIT_FORM = "apps.authentication.wagtail_forms.WagtailUserEditForm"
DATA_UPLOAD_MAX_NUMBER_FIELDS = 10_000

# https://docs.djangoproject.com/en/5.2/ref/settings/#serialization-modules
SERIALIZATION_MODULES = {"json": "djmoney.serializers"}
