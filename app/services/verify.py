"""
Reverse-image verification.

In production this calls Google Vision API's Web Detection to find where else
an image appears online — many matches across unrelated profiles is a strong
catfishing signal. Without an API key it returns a deterministic mock so the
endpoint is testable locally.

Required env var for live detection:
    GOOGLE_VISION_API_KEY
"""
import os
import base64
import hashlib
import logging

import requests

logger = logging.getLogger("safecircle.verify")
_KEY = os.getenv("GOOGLE_VISION_API_KEY")
_VISION_URL = "https://vision.googleapis.com/v1/images:annotate"


def _classify(match_count: int) -> tuple[str, str]:
    """Turn a match count into a result label + human explanation."""
    if match_count == 0:
        return "inconclusive", "Slika nije pronadjena nigde online. Nema dovoljno podataka."
    if match_count <= 2:
        return "authentic", "Slika se pojavljuje na malo mesta — verovatno autentican profil."
    return "suspicious", f"Slika pronadjena na {match_count} mesta — moguc lazni profil (catfishing)."


def verify_image(image_bytes: bytes) -> dict:
    """Return {result, match_count, detail} for an uploaded image."""
    if not _KEY:
        # Deterministic mock: derive a stable pseudo count from the image hash
        # so the same image always returns the same result during development.
        h = int(hashlib.sha256(image_bytes).hexdigest(), 16)
        match_count = h % 6
        result, detail = _classify(match_count)
        logger.info("Mock verify -> %s (%d)", result, match_count)
        return {"result": result, "match_count": match_count, "detail": detail}

    payload = {
        "requests": [{
            "image": {"content": base64.b64encode(image_bytes).decode()},
            "features": [{"type": "WEB_DETECTION", "maxResults": 20}],
        }]
    }
    resp = requests.post(f"{_VISION_URL}?key={_KEY}", json=payload, timeout=15)
    resp.raise_for_status()
    web = resp.json()["responses"][0].get("webDetection", {})
    pages = web.get("pagesWithMatchingImages", [])
    match_count = len(pages)
    result, detail = _classify(match_count)
    return {"result": result, "match_count": match_count, "detail": detail}
