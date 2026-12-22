import os
import logging
import httpx
from pathlib import Path
from typing import List, Dict, Any, Optional
from app.schemas import DailyBriefGroup
from app.email_links import SUBSCRIBE, UNSUBSCRIBE, link_url, release_link_send

logger = logging.getLogger("DailyDiff.email")

def build_email_html(brief_group: DailyBriefGroup, unsubscribe_link: Optional[str] = None) -> str:
    """Compile the daily briefs into a beautiful, clean, responsive HTML email layout.

    unsubscribe_link is private to one recipient. Without it, the footer points to the website form.
    """
    import html as _html
    import re as _re

    # Max characters per field (cut at a sentence end where possible; a bold lead
    # sentence in the description is always kept). Set a value to None for full text.
    MAX_DESC_CHARS = 150
    MAX_WHY_CHARS = 130
    MAX_WHO_CHARS = 100

    date = brief_group.date
    briefs = brief_group.briefs

    category_colors = {
        "Tech Shift": "#f97316",
        "Cool Tool": "#a855f7",
        "Career & Learning": "#06b6d4",
        "Ecosystem Update": "#eab308",
        "Watchlist": "#ec4899",
    }

    def _trim(value, limit) -> str:
        text = str(value if value is not None else "").strip()
        if not limit or len(text) <= limit:
            return text
        lead = _re.match(r"\*\*.+?\*\*", text, flags=_re.DOTALL)
        floor = lead.end() if lead else 0
        cut = -1
        for m in _re.finditer(r"[.!?](?=\s)", text):
            if floor <= m.end() <= limit:
                cut = m.end()
        if cut != -1:
            return text[:cut]
        if floor:
            return text[:floor]
        return text[:limit].rsplit(" ", 1)[0].rstrip(",;:") + "…"

    def _fmt(value) -> str:
        """Escape text, turn **bold** / `code` markdown into real HTML, keep line breaks."""
        text = _html.escape(str(value if value is not None else "").strip())
        text = _re.sub(r"\*\*(.+?)\*\*", r"<strong style=\"color:#ffffff;\">\1</strong>", text, flags=_re.DOTALL)
        text = _re.sub(
            r"`([^`]+)`",
            r"<code style=\"background-color:#0c0d12; color:#e5e7eb; padding:1px 4px; border-radius:3px; font-family:Consolas,'Courier New',monospace; font-size:12px;\">\1</code>",
            text,
        )
        return text.replace("\n", "<br>")

    show_conf = os.getenv("SHOW_CONFIDENCE", "false").lower() == "true"

    items_html = ""
    for item in briefs:
        color = category_colors.get(item.category, "#3b82f6")
        if item.source_url:
            title_html = (
                f'<a href="{_html.escape(str(item.source_url), quote=True)}" '
                f'style="color: #ffffff; text-decoration: none;">{_fmt(item.title)} '
                f'<span style="color: #60a5fa; font-weight: 500;">&rarr;</span></a>'
            )
        else:
            title_html = _fmt(item.title)

        conf_str = f" | Confidence: {item.confidence}%" if (show_conf and item.confidence is not None) else ""

        label_style = f"color: {color}; font-weight: 700; font-size: 11px; text-transform: uppercase; letter-spacing: 0.05em;"
        body_style = "font-size: 13px; line-height: 1.55; color: #d1d5db;"

        items_html += f"""
        <table width="100%" border="0" cellspacing="0" cellpadding="0" role="presentation" style="margin-bottom: 10px; background-color: #1e2130; border-left: 4px solid {color}; border-radius: 4px;">
            <tr>
                <td class="card-pad" style="padding: 11px 16px 2px 16px;">
                    <table width="100%" border="0" cellspacing="0" cellpadding="0" role="presentation">
                        <tr>
                            <td align="left" valign="middle" style="font-size: 11px; font-weight: 600; text-transform: uppercase; letter-spacing: 0.05em; color: {color};">
                                <span style="background-color: rgba(255,255,255,0.04); padding: 3px 8px; border-radius: 3px; white-space: nowrap;">{_html.escape(str(item.category))}</span>
                            </td>
                            <td align="right" valign="middle" style="font-size: 12px; color: #9ca3af; line-height: 1.4;">
                                Verdict: <strong style="color: #e5e7eb;">{_html.escape(str(item.verdict))}</strong>{_html.escape(conf_str)}
                            </td>
                        </tr>
                    </table>
                </td>
            </tr>
            <tr>
                <td class="card-pad" style="padding: 3px 16px 2px 16px;">
                    <h3 style="margin: 0; font-size: 17px; line-height: 1.3; color: #ffffff; font-weight: 700;">{title_html}</h3>
                </td>
            </tr>
            <tr>
                <td class="card-pad" style="padding: 2px 16px 0 16px; {body_style}">
                    {_fmt(_trim(item.description, MAX_DESC_CHARS))}
                </td>
            </tr>
            <tr>
                <td class="card-pad" style="padding: 6px 16px 0 16px; {body_style}">
                    <span style="{label_style}">Why it matters</span>&nbsp; {_fmt(_trim(item.why_it_matters, MAX_WHY_CHARS))}
                </td>
            </tr>
            <tr>
                <td class="card-pad" style="padding: 5px 16px 12px 16px; {body_style}">
                    <span style="{label_style}">Who cares</span>&nbsp; {_fmt(_trim(item.who_cares, MAX_WHO_CHARS))}
                </td>
            </tr>
        </table>
        """

    if unsubscribe_link:
        unsubscribe_html = f'<a href="{_html.escape(unsubscribe_link, quote=True)}" style="color: #60a5fa; text-decoration: underline;">Unsubscribe</a>'
    else:
        unsubscribe_html = 'To unsubscribe, <a href="https://dailydiff.in/?mode=unsubscribe" style="color: #60a5fa; text-decoration: underline;">request a link on our website</a>.'

    html = f"""
    <!DOCTYPE html>
    <html lang="en">
    <head>
        <meta charset="utf-8">
        <meta name="viewport" content="width=device-width, initial-scale=1.0">
        <meta name="color-scheme" content="dark">
        <meta name="supported-color-schemes" content="dark">
        <title>DailyDiff Tech Intelligence</title>
        <style>
            body {{ margin: 0; padding: 0; -webkit-text-size-adjust: 100%; -ms-text-size-adjust: 100%; }}
            table {{ border-collapse: collapse; }}
            @media only screen and (max-width: 620px) {{
                .outer-pad {{ padding: 8px 6px !important; }}
                .container {{ width: 100% !important; }}
                .container-pad {{ padding: 16px 10px !important; }}
                .card-pad {{ padding-left: 12px !important; padding-right: 12px !important; }}
            }}
        </style>
    </head>
    <body style="background-color: #0c0d12; color: #f3f4f6; font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif; margin: 0; padding: 0;">
        <table width="100%" border="0" cellspacing="0" cellpadding="0" role="presentation" style="background-color: #0c0d12;">
            <tr>
                <td align="center" class="outer-pad" style="padding: 16px 10px;">
                    <table class="container" width="600" border="0" cellspacing="0" cellpadding="0" role="presentation" style="width: 100%; max-width: 600px; background-color: #141620; border: 1px solid #1f2937; border-radius: 8px; text-align: left;">
                        <tr>
                            <td class="container-pad" style="padding: 24px 22px;">
                                <table width="100%" border="0" cellspacing="0" cellpadding="0" role="presentation">
                                    <tr>
                                        <td align="center" style="padding-bottom: 16px; border-bottom: 1px solid #1f2937;">
                                            <h1 style="margin: 0 0 4px 0; font-size: 24px; font-weight: 700; color: #60a5fa; letter-spacing: -0.02em;">DailyDiff</h1>
                                            <p style="margin: 0; font-size: 11px; color: #9ca3af; text-transform: uppercase; letter-spacing: 0.1em; line-height: 1.5;">We scan the noise. Five things survive.</p>
                                            <p style="margin: 3px 0 0 0; font-size: 11px; color: #6b7280;">Published on {date}</p>
                                        </td>
                                    </tr>
                                    <tr>
                                        <td style="padding-top: 16px;">
                                            {items_html}
                                        </td>
                                    </tr>
                                    <tr>
                                        <td align="center" style="padding-top: 14px; border-top: 1px solid #1f2937; font-size: 11px; color: #6b7280; line-height: 1.6;">
                                            <p style="margin: 0 0 4px 0;">You received this because you subscribed to DailyDiff Tech Intelligence.</p>
                                            <p style="margin: 0;">{unsubscribe_html}</p>
                                            <p style="margin: 10px 0 0 0;">Built by <a href="https://shlokbam.in/?utm_source=dailydiff&amp;utm_medium=email&amp;utm_campaign=brief" style="color: #9ca3af; text-decoration: underline;">Shlok Bam</a> &middot; <a href="https://shlokbam.in/?utm_source=dailydiff&amp;utm_medium=email&amp;utm_campaign=brief" style="color: #9ca3af; text-decoration: none;">shlokbam.in</a></p>
                                        </td>
                                    </tr>
                                </table>
                            </td>
                        </tr>
                    </table>
                </td>
            </tr>
        </table>
    </body>
    </html>
    """
    return html

def dispatch_emails(emails: List[str], brief_group: DailyBriefGroup):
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
                    "subject": f"[DailyDiff] Tech Intelligence Brief for {brief_group.date}",
                    "htmlContent": build_email_html(brief_group, link_url(UNSUBSCRIBE, recipient))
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
                msg["Subject"] = f"[DailyDiff] Tech Intelligence Brief for {brief_group.date}"
                msg["From"] = f"DailyDiff <{SMTP_EMAIL}>"
                msg["To"] = recipient
                
                # Attach responsive HTML brief content
                part = MIMEText(build_email_html(brief_group, link_url(UNSUBSCRIBE, recipient)), "html")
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
                    "subject": f"[DailyDiff] Curated brief for {brief_group.date}",
                    "html": build_email_html(brief_group, link_url(UNSUBSCRIBE, recipient))
                })
            logger.info("Resend email dispatch completed.")
            return
        except Exception as e:
            logger.error(f"Failed to dispatch emails via Resend: {e}")
            
    # 4. Fallback to local files if both delivery methods are unavailable or failed
    logger.warning("No active email delivery method succeeded. Logging output to local file...")
    log_dir = Path(__file__).resolve().parent.parent.parent / "logs"
    log_dir.mkdir(exist_ok=True)
    log_path = log_dir / f"email_dispatch_{brief_group.date}.html"
    with open(log_path, "w") as f:
        f.write(build_email_html(brief_group))
    logger.info(f"Saved simulated email HTML to {log_path} for manual verification.")

def _build_service_email(title: str, body_html: str) -> str:
    """Shared layout for the short account emails (links and confirmations)."""
    return f"""
    <!DOCTYPE html>
    <html>
    <head>
        <meta charset="utf-8">
        <title>{title}</title>
    </head>
    <body style="background-color: #0c0d12; color: #f3f4f6; font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif; margin: 0; padding: 0;">
        <table width="100%" border="0" cellspacing="0" cellpadding="0" style="background-color: #0c0d12; padding: 40px 0;">
            <tr>
                <td align="center">
                    <table width="550" border="0" cellspacing="0" cellpadding="0" style="background-color: #141620; border: 1px solid #1f2937; border-radius: 8px; padding: 40px; text-align: left;">
                        <tr>
                            <td align="center" style="padding-bottom: 25px; border-bottom: 1px solid #1f2937;">
                                <h1 style="margin: 0 0 5px 0; font-size: 24px; font-weight: 700; color: #6b7280; letter-spacing: -0.02em;">DailyDiff</h1>
                                <p style="margin: 0; font-size: 11px; color: #9ca3af; text-transform: uppercase; letter-spacing: 0.15em;">Subscription Service</p>
                            </td>
                        </tr>
                        <tr>
                            <td style="padding: 30px 0; font-size: 15px; line-height: 1.6; color: #d1d5db;">
                                {body_html}
                                <p style="margin-bottom: 0;">Thank you for reading with us,<br><em style="color: #60a5fa;">The DailyDiff Team</em></p>
                            </td>
                        </tr>
                        <tr>
                            <td align="center" style="padding-top: 25px; border-top: 1px solid #1f2937; font-size: 12px; color: #6b7280;">
                                <p style="margin: 0;"><a href="https://dailydiff.in" style="color: #60a5fa; text-decoration: none; font-weight: 500;">Visit Dashboard</a></p>
                                <p style="margin: 10px 0 0 0; font-size: 11px;">Built by <a href="https://shlokbam.in/?utm_source=dailydiff&amp;utm_medium=email&amp;utm_campaign=unsubscribe" style="color: #9ca3af; text-decoration: underline;">Shlok Bam</a> &middot; shlokbam.in</p>
                            </td>
                        </tr>
                    </table>
                </td>
            </tr>
        </table>
    </body>
    </html>
    """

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

def _dispatch_link_email(purpose: str, email: str, subject: str, title: str, intro: str, link_text: str, outro: str):
    """Send one private link. If it can't be sent, lift the cooldown so the visitor can retry."""
    import html as _html

    link = link_url(purpose, email)
    if not link:
        release_link_send(purpose, email)
        logger.error("EMAIL_LINK_SECRET is not set: link email not sent")
        return
    body_html = f"""<p style="margin-top: 0;">Hello,</p>
                                <p>{intro}</p>
                                <p><a href="{_html.escape(link, quote=True)}" style="color: #60a5fa; font-weight: 600;">{link_text}</a></p>
                                <p>{outro}</p>"""
    if not _send_service_email(email, subject, _build_service_email(title, body_html), f"{purpose} link"):
        release_link_send(purpose, email)

def dispatch_subscribe_link(email: str, already_subscribed: bool):
    """Email a private confirmation link, or say so if the address is already on the list."""
    if already_subscribed:
        body_html = """<p style="margin-top: 0;">Hello,</p>
                                <p>You're already subscribed to the <strong>DailyDiff Tech Intelligence Briefing</strong>, so there's nothing to do.</p>
                                <p>If you didn't ask for this, you can ignore this email.</p>"""
        html_content = _build_service_email("You're already subscribed", body_html)
        if not _send_service_email(email, "[DailyDiff] You're already subscribed", html_content, "already subscribed"):
            release_link_send(SUBSCRIBE, email)
        return
    _dispatch_link_email(
        SUBSCRIBE, email, "[DailyDiff] Confirm your subscription", "Confirm your DailyDiff subscription",
        "Someone asked to subscribe this address to the <strong>DailyDiff Tech Intelligence Briefing</strong>. If it was you, use this link and confirm:",
        "Confirm my subscription",
        "The link works for 48 hours. If it wasn't you, ignore this email and you won't be subscribed.",
    )

def dispatch_unsubscribe_link(email: str):
    """Email a subscriber their private unsubscribe link."""
    _dispatch_link_email(
        UNSUBSCRIBE, email, "[DailyDiff] Your unsubscribe link", "Unsubscribe from DailyDiff",
        "Someone asked to unsubscribe this address from the <strong>DailyDiff Tech Intelligence Briefing</strong>. If it was you, use this link and confirm:",
        "Unsubscribe from DailyDiff",
        "If it wasn't you, ignore this email. You'll stay subscribed.",
    )

def dispatch_subscribe_confirmation(email: str):
    """Tell a new subscriber they're on the list, with their own way out."""
    import html as _html

    link = link_url(UNSUBSCRIBE, email)
    way_out = f'<p>Changed your mind? <a href="{_html.escape(link, quote=True)}" style="color: #60a5fa;">Unsubscribe</a> at any time.</p>' if link else ""
    body_html = f"""<p style="margin-top: 0;">Hello,</p>
                                <p>Your subscription to the <strong>DailyDiff Tech Intelligence Briefing</strong> is confirmed.</p>
                                <p>You'll get up to five short briefs every Monday, Wednesday and Friday morning (IST).</p>
                                {way_out}"""
    html_content = _build_service_email("You're subscribed to DailyDiff", body_html)
    _send_service_email(email, "[DailyDiff] You're subscribed", html_content, "subscribe confirmation")

def dispatch_unsubscribe_confirmation(email: str):
    """Send a polite unsubscribe confirmation email to the user."""
    body_html = """<p style="margin-top: 0;">Hello,</p>
                                <p>This email confirms that you have been successfully unsubscribed from the <strong>DailyDiff Tech Intelligence Briefing</strong>. You will no longer receive our thrice-weekly newsletters in your inbox.</p>
                                <p>We are sorry to see you go! If this was an accident, or if you ever change your mind and want to stay updated with simplified tech tools, home-servers, and coding guides, you can resubscribe at any time on our website.</p>"""
    html_content = _build_service_email("Unsubscribed from DailyDiff", body_html)
    _send_service_email(email, "[DailyDiff] Unsubscribe Confirmation", html_content, "unsubscribe confirmation")
