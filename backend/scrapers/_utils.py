"""Utilidades compartidas por los scrapers."""

import re
import unicodedata

USER_AGENT = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
    "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/125.0.0.0 "
    "Safari/537.36"
)

VIEWPORT = {"width": 1440, "height": 900}


def slugify(text: str) -> str:
    """Convierte 'Puerto Montt' -> 'puerto-montt', 'Concepción' -> 'concepcion'."""
    text = unicodedata.normalize("NFKD", text)
    text = "".join(c for c in text if not unicodedata.combining(c))
    text = text.lower().strip()
    text = re.sub(r"[^a-z0-9]+", "-", text)
    return text.strip("-")


def parse_price(text: str) -> int:
    """Extrae un entero CLP desde texto tipo '$ 26.520' o '$272,169 CLP'."""
    digits = re.sub(r"[^\d]", "", text or "")
    return int(digits) if digits else 0
