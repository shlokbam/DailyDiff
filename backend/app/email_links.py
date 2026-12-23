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


LOGO = (
    '<svg width="30" height="30" viewBox="0 0 32 32" aria-hidden="true"><rect width="32" height="13" rx="2" fill="#F3B9C0"/>'
    '<rect x="4" y="5.2" width="10" height="2.6" fill="#A6303C"/><rect y="15" width="32" height="17" rx="2" fill="#0B6B3A"/>'
    '<rect x="4" y="22.2" width="10" height="2.6" fill="#fff"/><rect x="7.7" y="18.5" width="2.6" height="10" fill="#fff"/></svg>'
)


def _page(title: str, body: str, sign: str = "minus") -> str:
    """One account page. sign is the giant shape behind it: "plus" opens into a plus, "minus" stays a minus."""
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<meta name="robots" content="noindex">
<meta name="color-scheme" content="light dark">
<title>{title} | DailyDiff</title>
<style>
:root{{color-scheme:light dark;--paper:#FAFCFD;--ink:#14233B;--soft:#51617A;--keep:#0B6B3A;--keep-bg:#DFF5E6;--keep-gutter:#BFE8CC;--cut:#A6303C;--cut-bg:#FBE6E8;--cut-gutter:#F6D3D7;--btn:#14233B;--btn-ink:#fff;--faint:.13}}
@media(prefers-color-scheme:dark){{:root{{--paper:#13203A;--ink:#EDF3F9;--soft:#A9B9CD;--keep:#7EDCA6;--keep-bg:#17443F;--keep-gutter:#1F5A4C;--cut:#FF9DA8;--cut-bg:#3B2540;--cut-gutter:#51304B;--btn:#EDF3F9;--btn-ink:#13203A;--faint:.2}}}}
*{{box-sizing:border-box}}
body{{margin:0;padding:22px 24px 60px;background:var(--paper);color:var(--ink);font:400 17px/1.55 'Schibsted Grotesk',Arial,sans-serif}}
.logo{{display:inline-flex;align-items:center;gap:11px;font-weight:800;font-size:22px;letter-spacing:-.03em;text-decoration:none}}
main{{max-width:520px;margin:0 auto;padding-top:12vh}}
h1{{margin:0;font-size:clamp(34px,6vw,46px);font-weight:800;line-height:1.1;letter-spacing:-.04em;text-wrap:balance}}
p,form{{margin:18px 0 0}}a{{color:inherit;text-underline-offset:3px}}
.line{{display:flex}}.line b{{width:44px;flex:none;text-align:center;padding:12px 0;font-size:18px}}.line span{{flex:1;padding:12px 16px;overflow-wrap:anywhere}}
.plus{{background:var(--keep-bg)}}.plus b{{background:var(--keep-gutter);color:var(--keep)}}
.minus{{background:var(--cut-bg)}}.minus b{{background:var(--cut-gutter);color:var(--cut)}}.minus span{{text-decoration:line-through}}
button{{background:var(--btn);color:var(--btn-ink);border:0;border-radius:6px;padding:13px 20px;font:inherit;font-weight:700;cursor:pointer}}
:focus-visible{{outline:3px solid var(--ink);outline-offset:2px}}
.sign{{position:fixed;inset:0;z-index:-1;overflow:hidden;pointer-events:none;opacity:var(--faint)}}
.sign i{{position:absolute;left:60%;top:54%;width:88vmax;height:22vmax;margin:-11vmax 0 0 -44vmax;background:var(--cut);transform:rotate(-14deg)}}
.sign.plus{{background:none}}.sign.plus i{{background:var(--keep);transform:none;animation:turn 1.6s cubic-bezier(.6,0,.2,1)}}.sign.plus i+i{{transform:rotate(90deg);animation-name:open}}
@keyframes turn{{from{{background:var(--cut);transform:rotate(-14deg)}}}}
@keyframes open{{from{{background:var(--cut);transform:rotate(-14deg)}}}}
@media(prefers-reduced-motion:reduce){{.sign i{{animation:none!important}}}}
</style>
</head>
<body>
<div class="sign {sign}" aria-hidden="true"><i></i><i></i></div>
<a class="logo" href="https://dailydiff.in">{LOGO}DailyDiff</a>
<main>
<h1>{title}</h1>
{body}
</main>
</body>
</html>"""


HOME_LINK = '<p><a href="https://dailydiff.in">Go to DailyDiff</a></p>'


def confirm_page(purpose: str, email: str, token: str) -> str:
    query = urlencode({"email": normalize_email(email), "token": token})
    action = html.escape(f"/api/{purpose}/confirm?{query}", quote=True)
    if purpose == SUBSCRIBE:
        title, sign, mark, button, leave = "Subscribe to DailyDiff?", "plus", "+", "Confirm subscription", "Go to DailyDiff"
        text = "We'll send up to five stories to this address every Monday, Wednesday and Friday."
    else:
        title, sign, mark, button, leave = "Unsubscribe from DailyDiff?", "minus", "&minus;", "Unsubscribe", "Stay subscribed"
        text = "This address will stop getting our editions."
    return _page(title, f"""<p class="line {sign}"><b>{mark}</b><span>{html.escape(normalize_email(email))}</span></p>
<p>{text}</p>
<form method="post" action="{action}"><button type="submit">{button}</button></form>
<p><a href="https://dailydiff.in">{leave}</a></p>""", sign)


def done_page(purpose: str) -> str:
    if purpose == SUBSCRIBE:
        return _page("You're subscribed", '<p>Your next edition will arrive by email.</p><p><a href="https://dailydiff.in">Read the latest edition</a></p>', "plus")
    return _page("You're unsubscribed", f"<p>You won't receive any more editions.</p>{HOME_LINK}")


def invalid_page(purpose: str) -> str:
    if purpose == SUBSCRIBE:
        text = ('It\'s incomplete or older than 48 hours. '
                '<a href="https://dailydiff.in">Enter your email again</a> to get a new one.')
    else:
        text = ('Nothing has changed. Use the full link from your latest DailyDiff email, or '
                '<a href="https://dailydiff.in/?mode=unsubscribe">request a new one</a>.')
    return _page("This link doesn't work", f"<p>{text}</p>")


def error_page() -> str:
    return _page("We couldn't save your change", f"<p>Nothing has changed yet. Open the link from your email again in a few minutes.</p>{HOME_LINK}")
