"""Future optional AI integration point; this module never makes network calls."""


def get_status():
    return {
        "status": "not_configured",
        "message": "Optional AI key not set — running on Local Voice Parser",
    }


def parse_with_gemini(_text):
    """Provide an explicit no-key response until an integration is intentionally added."""
    return get_status()
