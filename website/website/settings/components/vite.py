"""
django-vite settings.
"""

from website.settings import BASE_DIR

DJANGO_VITE = {
    "default": {
        # Prefix appended to STATIC_URL when resolving asset URLs.
        # Assets are built into static/dist/, so this maps /static/ -> /static/dist/.
        "static_url_prefix": "dist",
        "manifest_path": BASE_DIR / "static" / "dist" / ".vite" / "manifest.json",
        "dev_mode": False,
    }
}
