import os
import logging
import httpx
from pathlib import Path
from typing import List
from app.schemas import EditionEmail
from app.email_links import SUBSCRIBE, UNSUBSCRIBE, link_url, release_link_send
from app.email_templates import SITE, SOFT, account_email, edition_email, edition_subject, esc

logger = logging.getLogger("DailyDiff.email")

def dispatch_emails(emails: List[str], edition: EditionEmail):
    """Dispatch daily email briefs using Brevo API, Gmail SMTP, Resend API, or local HTML log fallback."""
    if not emails:
        logger.info("No active subscribers to notify.")
        return

    # 1. Try Brevo HTTP API sending if configured (Best for Render Free Tier)
    from app.config import BREVO_API_KEY, SMTP_EMAIL, SMTP_PASSWORD
    
    if BREVO_API_KEY:
        try:
            logger.info(f"Dispatching email briefs to {len(emails)} subscribers via Brevo HTTP API...")
            headers = {
                "api-key": BREVO_API_KEY,
                "content-type": "application/json",
                "accept": "application/json"
            }
            sender_email = SMTP_EMAIL if SMTP_EMAIL else "briefs@dailydiff.in"
            sender = {
                "name": "DailyDiff",
                "email": sender_email
            }
            
            for recipient in emails:
                payload = {
                    "sender": sender,
                    "to": [{"email": recipient}],
                    "subject": edition_subject(edition),
                    "htmlContent": edition_email(edition, link_url(UNSUBSCRIBE, recipient))
                }
                response = httpx.post("https://api.brevo.com/v3/smtp/email", json=payload, headers=headers, timeout=15)
                if response.status_code != 201 and response.status_code != 200:
                    logger.error(f"Brevo API failed for {recipient}: Status {response.status_code} - {response.text}")
                    raise Exception(f"Brevo API error: {response.text}")
                    
            logger.info("Brevo HTTP API email dispatch completed successfully.")
            return
        except Exception as e:
            logger.error(f"Failed to dispatch emails via Brevo: {e}. Trying SMTP fallback...")

    # 2. Try Gmail SMTP sending if configured
    if SMTP_EMAIL and SMTP_PASSWORD:
        try:
            import smtplib
            from email.mime.text import MIMEText
            from email.mime.multipart import MIMEMultipart
            
            logger.info(f"Connecting to Gmail SMTP server to send briefs to {len(emails)} subscribers...")
            server = smtplib.SMTP_SSL("smtp.gmail.com", 465, timeout=15)
            server.login(SMTP_EMAIL, SMTP_PASSWORD)
            
            for recipient in emails:
                msg = MIMEMultipart("alternative")
                msg["Subject"] = edition_subject(edition)
                msg["From"] = f"DailyDiff <{SMTP_EMAIL}>"
                msg["To"] = recipient
                
                # Attach responsive HTML brief content
                part = MIMEText(edition_email(edition, link_url(UNSUBSCRIBE, recipient)), "html")
                msg.attach(part)
                
                server.sendmail(SMTP_EMAIL, recipient, msg.as_string())
                
            server.quit()
            logger.info("Gmail SMTP email dispatch completed successfully.")
            return
        except Exception as e:
            logger.error(f"Failed to dispatch emails via SMTP: {e}. Trying Resend fallback...")
            
    # 3. Try Resend API sending if configured
    resend_key = os.getenv("RESEND_API_KEY")
    if resend_key and not resend_key.startswith("your_"):
        try:
            import resend
            resend.api_key = resend_key
            logger.info(f"Dispatching email briefs to {len(emails)} subscribers via Resend...")
            
            for recipient in emails:
                resend.Emails.send({
                    "from": "DailyDiff <briefs@dailydiff.dev>" if "onboarding" not in resend_key else "DailyDiff <onboarding@resend.dev>",
                    "to": recipient,
                    "subject": edition_subject(edition),
                    "html": edition_email(edition, link_url(UNSUBSCRIBE, recipient))
                })
            logger.info("Resend email dispatch completed.")
            return
        except Exception as e:
            logger.error(f"Failed to dispatch emails via Resend: {e}")
            
    # 4. Fallback to local files if both delivery methods are unavailable or failed
    logger.warning("No active email delivery method succeeded. Logging output to local file...")
    log_dir = Path(__file__).resolve().parent.parent.parent / "logs"
    log_dir.mkdir(exist_ok=True)
    log_path = log_dir / f"email_dispatch_{edition.date}.html"
    with open(log_path, "w") as f:
        f.write(edition_email(edition))
    logger.info(f"Saved simulated email HTML to {log_path} for manual verification.")

def _send_service_email(email: str, subject: str, html_content: str, label: str) -> bool:
    """Send one account email via Brevo, Gmail SMTP or Resend. Returns True once a provider accepts it."""
    # 1. Try Brevo HTTP API sending if configured (Best for Render Free Tier)
    from app.config import BREVO_API_KEY, SMTP_EMAIL, SMTP_PASSWORD
    if BREVO_API_KEY:
        try:
            logger.info(f"Sending {label} email via Brevo HTTP API...")
            headers = {
                "api-key": BREVO_API_KEY,
                "content-type": "application/json",
                "accept": "application/json"
            }
            sender_email = SMTP_EMAIL if SMTP_EMAIL else "briefs@dailydiff.in"
            sender = {
                "name": "DailyDiff",
                "email": sender_email
            }
            payload = {
                "sender": sender,
                "to": [{"email": email}],
                "subject": subject,
                "htmlContent": html_content
            }
            response = httpx.post("https://api.brevo.com/v3/smtp/email", json=payload, headers=headers, timeout=15)
            if response.status_code == 201 or response.status_code == 200:
                logger.info(f"{label} email sent successfully via Brevo.")
                return True
            else:
                logger.error(f"Brevo API failed: Status {response.status_code} - {response.text}")
                raise Exception(f"Brevo API error: {response.text}")
        except Exception as e:
            logger.error(f"Failed to send {label} email via Brevo: {e}. Trying SMTP fallback...")

    # 2. Try Gmail SMTP sending if configured
    if SMTP_EMAIL and SMTP_PASSWORD:
        try:
            import smtplib
            from email.mime.text import MIMEText
            from email.mime.multipart import MIMEMultipart
            
            logger.info(f"Connecting to Gmail SMTP server to send {label} email...")
            server = smtplib.SMTP_SSL("smtp.gmail.com", 465, timeout=15)
            server.login(SMTP_EMAIL, SMTP_PASSWORD)
            
            msg = MIMEMultipart("alternative")
            msg["Subject"] = subject
            msg["From"] = f"DailyDiff <{SMTP_EMAIL}>"
            msg["To"] = email
            
            part = MIMEText(html_content, "html")
            msg.attach(part)
            
            server.sendmail(SMTP_EMAIL, email, msg.as_string())
            server.quit()
            logger.info(f"{label} email sent successfully via SMTP.")
            return True
        except Exception as e:
            logger.error(f"Failed to send {label} email via SMTP: {e}. Trying Resend fallback...")
            
    # 3. Try Resend API sending if configured
    resend_key = os.getenv("RESEND_API_KEY")
    if resend_key and not resend_key.startswith("your_"):
        try:
            import resend
            resend.api_key = resend_key
            logger.info(f"Sending {label} email via Resend...")
            resend.Emails.send({
                "from": "DailyDiff <briefs@dailydiff.dev>" if "onboarding" not in resend_key else "DailyDiff <onboarding@resend.dev>",
                "to": email,
                "subject": subject,
                "html": html_content
            })
            logger.info(f"{label} email sent successfully via Resend.")
            return True
        except Exception as e:
            logger.error(f"Failed to send {label} email via Resend: {e}")
            
    # 4. Fallback to local files if both delivery methods are unavailable
    logger.warning("No active email delivery method succeeded. Logging output to local file...")
    log_dir = Path(__file__).resolve().parent.parent.parent / "logs"
    log_dir.mkdir(exist_ok=True)
    log_path = log_dir / f"{label.replace(' ', '_')}_{email.replace('@', '_at_').replace('/', '_')}.html"
    with open(log_path, "w") as f:
        f.write(html_content)
    logger.info(f"Saved simulated {label} email HTML to {log_dir} for manual verification.")
    return False

def _dispatch_link_email(purpose: str, email: str, subject: str, title: str, text: str, button: str, after: str):
    """Send one private link. If it can't be sent, lift the cooldown so the visitor can retry."""
    link = link_url(purpose, email)
    if not link:
        release_link_send(purpose, email)
        logger.error("EMAIL_LINK_SECRET is not set: link email not sent")
        return
    html_content = account_email(title, email, purpose == SUBSCRIBE, text, button, link, after)
    if not _send_service_email(email, subject, html_content, f"{purpose} link"):
        release_link_send(purpose, email)

def dispatch_subscribe_link(email: str, already_subscribed: bool):
    """Email a private confirmation link, or say so if the address is already on the list."""
    if already_subscribed:
        html_content = account_email(
            "You're already subscribed", email, True,
            "This address is already on the DailyDiff list, so there's nothing to do.",
            after="If you didn't ask for this, you can ignore this email.",
        )
        if not _send_service_email(email, "[DailyDiff] You're already subscribed", html_content, "already subscribed"):
            release_link_send(SUBSCRIBE, email)
        return
    _dispatch_link_email(
        SUBSCRIBE, email, "[DailyDiff] Confirm your subscription", "Confirm your subscription",
        "Someone asked to add this address to DailyDiff. If it was you, confirm below.",
        "Confirm my subscription",
        "The link works for 48 hours. If it wasn't you, ignore this email and you won't be subscribed.",
    )

def dispatch_unsubscribe_link(email: str):
    """Email a subscriber their private unsubscribe link."""
    _dispatch_link_email(
        UNSUBSCRIBE, email, "[DailyDiff] Your unsubscribe link", "Unsubscribe from DailyDiff?",
        "Someone asked to remove this address. If it was you, confirm below.",
        "Unsubscribe",
        "If it wasn't you, ignore this email. You'll stay subscribed.",
    )

def dispatch_subscribe_confirmation(email: str):
    """Tell a new subscriber they're on the list, with their own way out."""
    link = link_url(UNSUBSCRIBE, email)
    way_out = f'Changed your mind? <a class="soft" href="{esc(link)}" style="color:{SOFT}">Unsubscribe</a> at any time.' if link else ""
    html_content = account_email(
        "You're subscribed", email, True,
        "You'll get up to five short stories every Monday, Wednesday and Friday morning (IST).",
        after=way_out,
    )
    _send_service_email(email, "[DailyDiff] You're subscribed", html_content, "subscribe confirmation")

def dispatch_unsubscribe_confirmation(email: str):
    """Confirm to someone that they're off the list."""
    html_content = account_email(
        "You're unsubscribed", email, False,
        "You won't receive any more DailyDiff editions.",
        after=f'If this was a mistake, you can <a class="soft" href="{SITE}" style="color:{SOFT}">subscribe again</a>.',
    )
    _send_service_email(email, "[DailyDiff] You're unsubscribed", html_content, "unsubscribe confirmation")
