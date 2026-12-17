"""Keep desktop entry links separate from the database and Telegram webhook."""
import re
from urllib.parse import urlsplit

DESK_ORIGIN = "https://mishka.alexeimachnev.workers.dev"
PRODUCTION = {"https://rkbperovo.duckdns.org", "https://mishka-kesson-app.onrender.com", DESK_ORIGIN}


def desktop_url(base, code):
    if base in PRODUCTION:
        # Browsers do not send fragments in access logs or Referer headers.
        return f"{DESK_ORIGIN}/desk#handoff={code}"
    return f"{base}/desk?handoff={code}"


def public_handoff(url):
    parts = urlsplit(url)
    match = re.fullmatch(r"handoff=(mkh_[a-zA-Z0-9_-]+)", parts.fragment or parts.query)
    if parts.path != "/desk" or not match:
        raise ValueError("Unexpected desktop link")
    return desktop_url(DESK_ORIGIN, match.group(1))
