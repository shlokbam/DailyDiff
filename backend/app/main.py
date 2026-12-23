import os
import logging
from fastapi import FastAPI, HTTPException, Request, status, Header, BackgroundTasks
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import HTMLResponse
from typing import List, Dict, Any
from app.schemas import SubscribeRequest, UnsubscribeRequest, DailyBriefGroup, EditionEmail
from app import email_links as links
from app.database import init_db, add_subscriber, is_subscribed, remove_subscriber, read_history, get_subscribers
from app.email_dispatcher import dispatch_emails, dispatch_subscribe_confirmation, dispatch_subscribe_link, dispatch_unsubscribe_confirmation, dispatch_unsubscribe_link

logger = logging.getLogger("DailyDiff.api")

# Initialize database schema
init_db()

app = FastAPI(
    title="DailyDiff API",
    description="Autonomous Agentic Tech Intelligence Platform API",
    version="1.0.0"
)

# CORS configurations for cross-origin React frontend requests
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Set Vercel URL here in production
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.get("/api/status")
@app.head("/api/status")
def get_status():
    """Verify backend system status."""
    return {"status": "online", "message": "DailyDiff API is fully operational"}

# Link pages carry a private token in their URL: don't cache it or pass it on to other sites
LINK_PAGE_HEADERS = {"Cache-Control": "no-store", "Referrer-Policy": "no-referrer"}

def _link_page(content: str, status_code: int = status.HTTP_200_OK) -> HTMLResponse:
    return HTMLResponse(content, status_code=status_code, headers=LINK_PAGE_HEADERS)

def _check_form_request(http_request: Request, email: str) -> bool:
    """Shared checks for both forms. Returns whether the address is subscribed."""
    # Render sits behind Cloudflare, which sets this header itself, so visitors can't fake it
    visitor = http_request.headers.get("cf-connecting-ip") or (http_request.client.host if http_request.client else "unknown")
    if not links.allow_visitor(visitor):
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail="Too many requests. Please try again in an hour."
        )
    unavailable = HTTPException(
        status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
        detail="This is temporarily unavailable. Please try again later."
    )
    if not links.is_configured():
        logger.error("EMAIL_LINK_SECRET is not set: can't create email links")
        raise unavailable
    try:
        return is_subscribed(email)
    except Exception as db_err:
        logger.error(f"Database error in subscription form: {type(db_err).__name__}")
        raise unavailable

@app.post("/api/subscribe")
def request_subscribe_link(request: SubscribeRequest, http_request: Request, background_tasks: BackgroundTasks):
    """Email a private confirmation link. Never adds anyone by itself."""
    subscribed = _check_form_request(http_request, request.email)
    # Replies never depend on whether the address is subscribed, so the form can't be used to find out
    wait = links.claim_link_send(links.SUBSCRIBE, request.email)
    if wait:
        return {"message": f"We already emailed this address. Check your inbox and spam folder. If it's not there, try again in {wait} minute{'' if wait == 1 else 's'}."}
    background_tasks.add_task(dispatch_subscribe_link, request.email, subscribed)
    return {"message": "Check your inbox to confirm your subscription. If you don't see the email, look in your spam folder or try again in 10 minutes."}

@app.get("/api/subscribe", response_class=HTMLResponse)
def subscribe_via_link(email: str = "", token: str = ""):
    """Show the confirm button. Changes nothing, because mail scanners open links on their own."""
    if not links.verify_token(links.SUBSCRIBE, email, token):
        return _link_page(links.invalid_page(links.SUBSCRIBE), status.HTTP_403_FORBIDDEN)
    return _link_page(links.confirm_page(links.SUBSCRIBE, email, token))

@app.post("/api/subscribe/confirm", response_class=HTMLResponse)
def confirm_subscribe(background_tasks: BackgroundTasks, email: str = "", token: str = ""):
    """Add the subscriber, if the token proves the link came from their inbox."""
    if not links.verify_token(links.SUBSCRIBE, email, token):
        return _link_page(links.invalid_page(links.SUBSCRIBE), status.HTTP_403_FORBIDDEN)
    try:
        added = add_subscriber(email)
    except Exception as db_err:
        logger.error(f"Database error in confirm_subscribe: {type(db_err).__name__}")
        return _link_page(links.error_page(), status.HTTP_503_SERVICE_UNAVAILABLE)
    if added:
        logger.info("Subscriber added via signed link")
        background_tasks.add_task(dispatch_subscribe_confirmation, email)
    return _link_page(links.done_page(links.SUBSCRIBE))

@app.post("/api/unsubscribe")
def request_unsubscribe_link(request: UnsubscribeRequest, http_request: Request, background_tasks: BackgroundTasks):
    """Email the subscriber their private unsubscribe link. Never removes anyone by itself."""
    subscribed = _check_form_request(http_request, request.email)
    if subscribed and links.claim_link_send(links.UNSUBSCRIBE, request.email) == 0:
        background_tasks.add_task(dispatch_unsubscribe_link, request.email)
    # Always the same reply: only subscribers have a wait here, so mentioning it would reveal who is subscribed
    return {"message": "If this address is subscribed, we've sent it a link to unsubscribe. If you don't see the email, look in your spam folder or try again in 10 minutes."}

@app.get("/api/unsubscribe", response_class=HTMLResponse)
def unsubscribe_via_link(email: str = "", token: str = ""):
    """Show the confirm button. Changes nothing, because mail scanners open links on their own."""
    if not links.verify_token(links.UNSUBSCRIBE, email, token):
        return _link_page(links.invalid_page(links.UNSUBSCRIBE), status.HTTP_403_FORBIDDEN)
    return _link_page(links.confirm_page(links.UNSUBSCRIBE, email, token))

@app.post("/api/unsubscribe/confirm", response_class=HTMLResponse)
def confirm_unsubscribe(background_tasks: BackgroundTasks, email: str = "", token: str = ""):
    """Remove the subscriber, if the token proves the link came from their inbox."""
    if not links.verify_token(links.UNSUBSCRIBE, email, token):
        return _link_page(links.invalid_page(links.UNSUBSCRIBE), status.HTTP_403_FORBIDDEN)
    try:
        removed = remove_subscriber(email)
    except Exception as db_err:
        logger.error(f"Database error in confirm_unsubscribe: {type(db_err).__name__}")
        return _link_page(links.error_page(), status.HTTP_503_SERVICE_UNAVAILABLE)
    if removed:
        logger.info("Subscriber removed via signed link")
        background_tasks.add_task(dispatch_unsubscribe_confirmation, email)
    return _link_page(links.done_page(links.UNSUBSCRIBE))


@app.get("/api/briefs/latest", response_model=DailyBriefGroup)
@app.head("/api/briefs/latest")
def get_latest_brief():
    """Retrieve the most recent published brief group."""
    history = read_history()
    if not history:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="No briefs published yet"
        )
    # The last element in history represents the latest daily brief group
    return history[-1]

@app.get("/api/briefs/archive", response_model=List[DailyBriefGroup])
def get_archive(page: int = 1, limit: int = 10):
    """Retrieve historical briefs with pagination (newest first)."""
    history = read_history()
    if not history:
        return []
        
    # Reverse to get newest first
    reversed_history = list(reversed(history))
    
    start_idx = (page - 1) * limit
    end_idx = start_idx + limit
    
    return reversed_history[start_idx:end_idx]

@app.get("/api/briefs/{date}", response_model=DailyBriefGroup)
def get_brief_by_date(date: str):
    """Retrieve the brief group for a specific date (Format: YYYY-MM-DD)."""
    history = read_history()
    brief = next((item for item in history if item.get("date") == date), None)
    if not brief:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"No brief found for date: {date}"
        )
    return brief

@app.post("/api/notify-subscribers")
def notify_subscribers(edition: EditionEmail, background_tasks: BackgroundTasks, token: str = Header(None, alias="X-Auth-Token")):
    """Notify all active email subscribers about the new brief group."""
    secret_token = os.getenv("NOTIFY_SECRET_TOKEN")
    
    # Simple token validation to prevent public abuse of the email dispatcher (fails closed)
    if not secret_token or token != secret_token:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or unconfigured notification authorization token"
        )
        
    try:
        emails = get_subscribers()
    except Exception as db_err:
        logger.error(f"Database error in notify_subscribers: {db_err}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Database connection or query failed: {db_err}"
        )
        
    if not emails:
        return {"message": "No active subscribers found. Dispatch skipped."}
        
    background_tasks.add_task(dispatch_emails, emails, edition)
    return {"message": f"Successfully queued notification emails to {len(emails)} subscribers"}

