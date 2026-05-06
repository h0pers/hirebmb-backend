"""
Email configuration settings.
"""

from website.settings import env

EMAIL_HOST = env.str("DJANGO_EMAIL_HOST", default="localhost")
EMAIL_PORT = env.int("DJANGO_EMAIL_PORT", default=25)
EMAIL_HOST_USER = env.str("DJANGO_EMAIL_HOST_USER", default="")
EMAIL_HOST_PASSWORD = env.str("DJANGO_EMAIL_HOST_PASSWORD", default="")
EMAIL_USE_TLS = env.bool("DJANGO_EMAIL_USE_TLS", default=False)

SERVER_EMAIL = env.str("DJANGO_SERVER_EMAIL", default="root@localhost")
DEFAULT_FROM_EMAIL = env.str("DJANGO_DEFAULT_FROM_EMAIL", default="webmaster@localhost")

_admin_name = env.str("DJANGO_ADMIN_NAME", default="")
_admin_email = env.str("DJANGO_ADMIN_EMAIL", default=None)
if _admin_email:
    ADMINS = [(_admin_name, _admin_email)]
