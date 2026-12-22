"""Signed email links: only someone who can read an inbox can subscribe or unsubscribe it."""
import hashlib
import hmac
import html
import math
import os
import threading
import time
from collections import deque
from typing import Deque, Dict, Optional, Tuple
from urllib.parse import urlencode

from app.config import BACKEND_API_URL

DEFAULT_API_URL = "https://dailydiff.onrender.com"

SUBSCRIBE = "subscribe"
UNSUBSCRIBE = "unsubscribe"

# Subscribe links expire. Unsubscribe links don't, so the one in an old newsletter keeps working.
SUBSCRIBE_LINK_SECONDS = 48 * 3600

# At most one link email of each kind per address in this window, so the forms can't flood an inbox
LINK_COOLDOWN_SECONDS = 600
# At most this many form requests per visitor in this window, so bots can't email long lists of addresses
VISITOR_LIMIT = 10
VISITOR_WINDOW_SECONDS = 3600

# Kept in memory: a restart clears both limits
_link_sent_at: Dict[Tuple[str, str], float] = {}
_visitor_requests: Dict[str, Deque[float]] = {}
_limits_lock = threading.Lock()


def normalize_email(email: str) -> str:
    return email.strip().lower()


def _secret() -> bytes:
    return os.getenv("EMAIL_LINK_SECRET", "").strip().encode()


def is_configured() -> bool:
    return bool(_secret())


def _sign(message: str) -> str:
    """Raises if the secret is missing, so an unsigned link is never produced."""
    secret = _secret()
    if not secret:
        raise RuntimeError("EMAIL_LINK_SECRET is not set")
    return hmac.new(secret, message.encode(), hashlib.sha256).hexdigest()


def _subscribe_token(email: str, expires: int) -> str:
    return f"{expires}.{_sign(f'subscribe:v1:{expires}:{normalize_email(email)}')}"


def make_token(purpose: str, email: str) -> str:
    """Sign an address for one purpose; a token for one can't be used for the other."""
    if purpose == SUBSCRIBE:
        return _subscribe_token(email, int(time.time()) + SUBSCRIBE_LINK_SECONDS)
    return _sign(f"unsubscribe:v1:{normalize_email(email)}")


def verify_token(purpose: str, email: str, token: str) -> bool:
    """Fails closed: no secret, no email, no token or an expired one means no match."""
    if not is_configured() or not email or not token:
        return False
    if purpose == SUBSCRIBE:
        expires = token.partition(".")[0]
        if not (expires.isascii() and expires.isdigit() and len(expires) <= 12) or int(expires) < time.time():
            return False
        expected = _subscribe_token(email, int(expires))
    else:
        expected = make_token(purpose, email)
    return hmac.compare_digest(expected.encode(), token.encode())


def link_url(purpose: str, email: str) -> Optional[str]:
    """The private link for one address, or None when the secret isn't set."""
    if not is_configured():
        return None
    base = (BACKEND_API_URL or os.getenv("RENDER_EXTERNAL_URL") or DEFAULT_API_URL).rstrip("/")
    query = urlencode({"email": normalize_email(email), "token": make_token(purpose, email)})
    return f"{base}/api/{purpose}?{query}"


def allow_visitor(visitor: str) -> bool:
    """False once a visitor has used up their form requests for the window."""
    now = time.monotonic()
    with _limits_lock:
        for key in [k for k, times in _visitor_requests.items() if now - times[-1] >= VISITOR_WINDOW_SECONDS]:
            del _visitor_requests[key]
        times = _visitor_requests.get(visitor, deque())
        while times and now - times[0] >= VISITOR_WINDOW_SECONDS:
            times.popleft()
        if len(times) >= VISITOR_LIMIT:
            return False
        times.append(now)
        _visitor_requests[visitor] = times
        return True


def claim_link_send(purpose: str, email: str) -> int:
    """Returns 0 and starts the cooldown if a link email may go out now, else the minutes left to wait."""
    key, now = (purpose, normalize_email(email)), time.monotonic()
    with _limits_lock:
        for old in [k for k, sent in _link_sent_at.items() if now - sent >= LINK_COOLDOWN_SECONDS]:
            del _link_sent_at[old]
        if key in _link_sent_at:
            return math.ceil((LINK_COOLDOWN_SECONDS - (now - _link_sent_at[key])) / 60)
        _link_sent_at[key] = now
        return 0


def release_link_send(purpose: str, email: str) -> None:
    """Drop the cooldown when the email couldn't be sent, so the visitor can retry."""
    with _limits_lock:
        _link_sent_at.pop((purpose, normalize_email(email)), None)


def _page(title: str, body: str, accent: str, button: str = "#2563eb") -> str:
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="utf-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <meta name="robots" content="noindex">
    <title>{title} | DailyDiff</title>
    <style>
        body {{ background-color: #0c0d12; color: #f3f4f6; font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif; margin: 0; padding: 40px 16px; text-align: center; }}
        .container {{ box-sizing: border-box; background-color: #141620; border: 1px solid #1f2937; border-top: 3px solid {accent}; border-radius: 8px; padding: 40px 28px; display: inline-block; width: 100%; max-width: 450px; margin-top: 10vh; }}
        h1 {{ margin: 0 0 15px 0; font-size: 22px; }}
        p {{ font-size: 15px; color: #d1d5db; line-height: 1.5; margin: 0 0 20px 0; overflow-wrap: anywhere; }}
        button {{ background-color: {button}; color: #ffffff; border: 0; border-radius: 6px; padding: 12px 24px; font: inherit; font-weight: 600; cursor: pointer; margin-bottom: 24px; }}
        a {{ color: #60a5fa; font-size: 14px; }}
    </style>
</head>
<body>
    <main class="container">
        <h1>{title}</h1>
        {body}
        <a href="https://dailydiff.in">Go to DailyDiff</a>
    </main>
</body>
</html>"""


def confirm_page(purpose: str, email: str, token: str) -> str:
    query = urlencode({"email": normalize_email(email), "token": token})
    action = html.escape(f"/api/{purpose}/confirm?{query}", quote=True)
    address = f"<strong>{html.escape(normalize_email(email))}</strong>"
    if purpose == SUBSCRIBE:
        title, text, label, color = "Subscribe to DailyDiff?", f"We'll send our briefs to {address}.", "Confirm subscription", "#2563eb"
    else:
        title, text, label, color = "Unsubscribe from DailyDiff?", f"{address} will stop receiving our briefs.", "Confirm unsubscribe", "#dc2626"
    return _page(
        title,
        f'<p>{text}</p><form method="post" action="{action}"><button type="submit">{label}</button></form>',
        "#60a5fa",
        color,
    )


def done_page(purpose: str) -> str:
    if purpose == SUBSCRIBE:
        return _page("You're subscribed", "<p>Your next DailyDiff brief will arrive by email.</p>", "#10b981")
    return _page("You're unsubscribed", "<p>You won't receive any more DailyDiff briefs.</p>", "#10b981")


def invalid_page(purpose: str) -> str:
    if purpose == SUBSCRIBE:
        text = ('This link is incomplete or older than 48 hours. '
                '<a href="https://dailydiff.in">Enter your email again</a> to get a new one.')
    else:
        text = ('Nothing has changed. Use the full link from your latest DailyDiff email, or '
                '<a href="https://dailydiff.in/?mode=unsubscribe">request a new one</a>.')
    return _page("This link isn't valid", f"<p>{text}</p>", "#ef4444")


def error_page() -> str:
    return _page(
        "Something went wrong",
        "<p>We couldn't save your change just now. Please open the link again in a few minutes.</p>",
        "#ef4444",
    )
