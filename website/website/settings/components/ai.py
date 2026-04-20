"""
AI / Anthropic settings.
"""

from website.settings import env

ANTHROPIC_API_KEY = env.str("ANTHROPIC_API_KEY")
ANTHROPIC_MODEL = env.str("ANTHROPIC_MODEL", default="claude-sonnet-4-6")
