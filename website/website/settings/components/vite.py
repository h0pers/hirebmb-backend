"""
django-vite settings.
"""

from website.settings import BASE_DIR, env

DJANGO_VITE = {
    "default": {
        "dev_server_host": env.str("VITE_DEV_SERVER_HOST", default="localhost"),
        "dev_server_port": env.int("VITE_DEV_SERVER_PORT", default=5173),
        # Prefix appended to STATIC_URL when resolving asset URLs.
        # Assets are built into static/dist/, so this maps /static/ -> /static/dist/.
        "static_url_prefix": "dist",
        "manifest_path": BASE_DIR / "static" / "dist" / ".vite" / "manifest.json",
    }
}
