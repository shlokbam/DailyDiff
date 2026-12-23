"""
The look of every DailyDiff email. Tables and inline styles, because email apps ignore most CSS.
Each coloured element also has a class, so apps that support it can switch to the dark theme.
"""

import html
import re
from datetime import date as _date
from typing import Optional

from app.schemas import EditionEmail

SITE = "https://dailydiff.in"
INK, SOFT, LINE = "#14233B", "#51617A", "#D5DEE7"
KEEP, KEEP_BG, KEEP_GUTTER = "#0B6B3A", "#DFF5E6", "#BFE8CC"
CUT, CUT_BG, CUT_GUTTER, CUT_INK = "#A6303C", "#FBE6E8", "#F6D3D7", "#7D3A43"
FONT = "font-family:'Schibsted Grotesk',Arial,Helvetica,sans-serif"
TABLE = 'role="presentation" cellpadding="0" cellspacing="0" border="0"'

DARK = """
.page{background:#0E1930!important}.card{background:#13203A!important}
.ink{color:#EDF3F9!important}.soft{color:#A9B9CD!important}.line{border-color:#2C3D5C!important}
.keep{color:#7EDCA6!important}.keep-bg{background:#17443F!important}.keep-gutter{background:#1F5A4C!important}
.cut{color:#FF9DA8!important}.cut-bg{background:#3B2540!important}.cut-gutter{background:#51304B!important}.cut-ink{color:#E3B3BF!important}
.btn{background:#EDF3F9!important}.btn a{color:#13203A!important}
"""

VERDICTS = {"INTEGRATE": "Use it", "READ": "Read it", "WATCH": "Watch it"}

# Longest text per story, cut at a sentence end where possible
MAX_DESC, MAX_WHY, MAX_WHO = 150, 170, 100

LOGO = (
    f'<table {TABLE}><tr><td style="padding-right:10px"><table {TABLE} width="26">'
    f'<tr><td height="10" align="center" style="height:10px;line-height:9px;font-size:13px;font-weight:bold;background:#F3B9C0;color:{CUT};font-family:Arial">&minus;</td></tr>'
    '<tr><td height="2" style="height:2px;font-size:0;line-height:0">&nbsp;</td></tr>'
    f'<tr><td height="15" align="center" style="height:15px;line-height:15px;font-size:15px;font-weight:bold;background:{KEEP};color:#ffffff;font-family:Arial">+</td></tr>'
    f'</table></td><td class="ink" style="{FONT};font-size:21px;font-weight:bold;letter-spacing:-.5px;color:{INK}">DailyDiff</td></tr></table>'
)


def esc(value) -> str:
    return html.escape(str(value if value is not None else "").strip(), quote=True)


def _plain(value) -> str:
    """One line of text without the Editor's **bold** and `code` marks."""
    text = re.sub(r"\*\*(.+?)\*\*", r"\1", str(value if value is not None else ""), flags=re.DOTALL)
    return " ".join(re.sub(r"`([^`]+)`", r"\1", text).split())


def _trim(value, limit: int) -> str:
    text = _plain(value)
    if len(text) <= limit:
        return text
    ends = [m.end() for m in re.finditer(r"[.!?](?=\s)", text) if m.end() <= limit]
    return text[:ends[-1]] if ends else text[:limit].rsplit(" ", 1)[0].rstrip(",;:") + "…"


def _lead(description) -> str:
    """The bold first sentence, which every published story has."""
    match = re.match(r"\s*\*\*(.+?)\*\*", str(description or ""), flags=re.DOTALL)
    return _plain(match[1]) if match else _trim(description, MAX_DESC)


def _web_url(url) -> Optional[str]:
    url = str(url or "").strip()
    return url if url.lower().startswith(("https://", "http://")) else None


def _long_date(iso: str) -> str:
    try:
        d = _date.fromisoformat(iso)
    except ValueError:
        return iso
    return f"{d:%A} {d.day} {d:%B %Y}"


def _layout(title: str, preview: str, rows: str, footer: str, campaign: str) -> str:
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<meta name="color-scheme" content="light dark">
<meta name="supported-color-schemes" content="light dark">
<title>{esc(title)}</title>
<style>
body{{margin:0;padding:0;-webkit-text-size-adjust:100%;-ms-text-size-adjust:100%}}table{{border-collapse:collapse}}
@media only screen and (max-width:620px){{.pad{{padding-left:16px!important;padding-right:16px!important}}.big{{font-size:32px!important}}}}
@media (prefers-color-scheme:dark){{{DARK}}}
</style>
</head>
<body class="page ink" style="margin:0;padding:0;background:#EEF3F7;{FONT};color:{INK}">
<div style="display:none;max-height:0;overflow:hidden">{esc(preview)}</div>
<table {TABLE} width="100%" class="page" style="background:#EEF3F7"><tr><td align="center" style="padding:20px 8px">
<table {TABLE} width="600" class="card" style="width:100%;max-width:600px;background:#FAFCFD;text-align:left">
<tr><td class="pad" style="padding:24px 28px 0">{LOGO}</td></tr>
{rows}
<tr><td class="pad line soft" style="padding:24px 28px 30px;border-top:1px solid {LINE};font-size:13px;line-height:1.6;color:{SOFT}">{footer}<br>Built by <a class="soft" href="https://shlokbam.in/?utm_source=dailydiff&amp;utm_medium=email&amp;utm_campaign={campaign}" style="color:{SOFT}">Shlok Bam</a></td></tr>
</table></td></tr></table>
</body>
</html>"""


def _headline_count(edition: EditionEmail) -> str:
    kept = len(edition.briefs)
    return f"{edition.found} found, {kept} kept" if edition.found else f"{kept} kept"


def edition_subject(edition: EditionEmail) -> str:
    if not edition.briefs:
        return f"DailyDiff for {_long_date(edition.date)}"
    return f"{_headline_count(edition)}: {_plain(edition.briefs[0].title)}"


def _story(brief) -> str:
    url, title = _web_url(brief.source_url), esc(_plain(brief.title))
    style = f"font-size:19px;line-height:1.3;font-weight:bold;color:{INK};text-decoration:none"
    heading = f'<a class="ink" href="{esc(url)}" style="{style}">{title}</a>' if url else f'<span class="ink" style="{style}">{title}</span>'
    verdict = esc(VERDICTS.get(str(brief.verdict).upper(), brief.verdict))
    return f"""<tr><td class="pad" style="padding:0 28px 14px"><table {TABLE} width="100%"><tr>
<td width="30" valign="top" align="center" class="keep keep-bg" style="width:30px;background:{KEEP_BG};color:{KEEP};font-size:20px;font-weight:bold;padding-top:12px">+</td>
<td valign="top" class="line" style="padding:12px 0 14px 16px;border-bottom:1px solid {LINE}">{heading}
<div class="ink" style="font-size:15px;line-height:1.5;padding-top:6px;color:{INK}">{esc(_lead(brief.description))}</div>
<div class="soft" style="font-size:15px;line-height:1.5;padding-top:6px;color:{SOFT}">{esc(_trim(brief.why_it_matters, MAX_WHY))}</div>
<div class="soft" style="font-size:14px;line-height:1.5;padding-top:8px;color:{SOFT}"><b class="keep" style="color:{KEEP}">{verdict}.</b> For {esc(_trim(brief.who_cares, MAX_WHO).rstrip("."))}.</div>
</td></tr></table></td></tr>"""


def _near_misses(edition: EditionEmail) -> str:
    link = f'<a class="ink" href="{SITE}" style="color:{INK};font-weight:bold">'
    cut = (edition.found or 0) - len(edition.briefs)
    more = f"{link}See all {cut} headlines we cut</a>" if cut > 1 else f"{link}Read it on DailyDiff</a>"
    rows = ""
    for miss in edition.near_misses:
        url, title = _web_url(miss.url), esc(_plain(miss.title))
        style = f"color:{CUT_INK};text-decoration:line-through"
        text = f'<a class="cut-ink" href="{esc(url)}" style="{style}">{title}</a>' if url else f'<span class="cut-ink" style="{style}">{title}</span>'
        rows += (f'<tr><td width="30" align="center" class="cut cut-gutter" style="width:30px;background:{CUT_GUTTER};color:{CUT};font-weight:bold;font-size:15px">&minus;</td>'
                 f'<td class="cut-bg" style="background:{CUT_BG};padding:7px 12px 7px 16px;font-size:14px;line-height:1.4">{text}</td></tr>')
    if rows:
        rows = (f'<div class="ink" style="font-size:19px;font-weight:bold;padding-bottom:4px;color:{INK}">Almost made it</div>'
                f'<div class="soft" style="font-size:15px;color:{SOFT};padding-bottom:12px">These passed the fact check but not the final pick.</div>'
                f'<table {TABLE} width="100%" style="margin-bottom:16px">{rows}</table>')
    return f'<tr><td class="pad" style="padding:16px 28px 28px">{rows}<div style="font-size:15px">{more}</div></td></tr>'


def edition_email(edition: EditionEmail, unsubscribe_link: Optional[str] = None) -> str:
    """unsubscribe_link is private to one recipient. Without it, the footer points to the website form."""
    kept = len(edition.briefs)
    if not kept:
        title = "Nothing worth keeping today."
    else:
        title = f"{edition.found} found. {kept} kept." if edition.found else f"{kept} kept."
    head = (f'<tr><td class="pad" style="padding:26px 28px 24px"><div class="soft" style="font-size:15px;color:{SOFT}">{esc(_long_date(edition.date))}</div>'
            f'<div class="big ink" style="font-size:40px;line-height:1.1;font-weight:bold;letter-spacing:-1.5px;padding-top:4px;color:{INK}">{title}</div></td></tr>')
    if unsubscribe_link:
        way_out = f'<a class="soft" href="{esc(unsubscribe_link)}" style="color:{SOFT}">Unsubscribe</a>'
    else:
        way_out = f'To unsubscribe, <a class="soft" href="{SITE}/?mode=unsubscribe" style="color:{SOFT}">request a link on our website</a>.'
    preview = ". ".join(_plain(b.title) for b in edition.briefs[1:3]) or "The latest from DailyDiff"
    return _layout(f"DailyDiff, {_long_date(edition.date)}", preview, head + "".join(map(_story, edition.briefs)) + _near_misses(edition),
                   f"You get this because you subscribed to DailyDiff. {way_out}", "brief")


def account_email(title: str, address: str, joining: bool, text: str, button: str = "", link: str = "", after: str = "") -> str:
    """The short emails about subscribing and leaving. text and after are our own HTML; everything else is escaped."""
    if joining:
        sign, gutter, row, sign_class, row_class, color, strike = "+", KEEP_GUTTER, KEEP_BG, "keep keep-gutter", "keep-bg ink", KEEP, ""
    else:
        sign, gutter, row, sign_class, row_class, color, strike = "&minus;", CUT_GUTTER, CUT_BG, "cut cut-gutter", "cut-bg ink", CUT, "text-decoration:line-through;"
    line = (f'<table {TABLE} width="100%"><tr><td width="36" align="center" class="{sign_class}" style="width:36px;background:{gutter};color:{color};font-weight:bold;font-size:18px">{sign}</td>'
            f'<td class="{row_class}" style="background:{row};color:{INK};padding:12px 16px;font-size:16px;{strike}word-break:break-all">{esc(address)}</td></tr></table>')
    action = ""
    if button and link:
        action = (f'<table {TABLE} style="margin-top:22px"><tr><td class="btn" style="background:{INK};border-radius:6px">'
                  f'<a href="{esc(link)}" style="display:inline-block;padding:13px 20px;color:#ffffff;font-weight:bold;font-size:16px;text-decoration:none">{esc(button)}</a></td></tr></table>')
    if after:
        after = f'<div class="soft" style="font-size:15px;line-height:1.55;padding-top:20px;color:{SOFT}">{after}</div>'
    rows = (f'<tr><td class="pad" style="padding:28px 28px 32px"><div class="ink" style="font-size:28px;line-height:1.15;font-weight:bold;letter-spacing:-.8px;padding-bottom:18px;color:{INK}">{esc(title)}</div>'
            f'{line}<div class="ink" style="font-size:16px;line-height:1.55;padding-top:18px;color:{INK}">{text}</div>{action}{after}</td></tr>')
    return _layout(title, re.sub(r"<[^>]+>", "", text), rows, f'<a class="soft" href="{SITE}" style="color:{SOFT}">Go to DailyDiff</a>',
                   "subscribe" if joining else "unsubscribe")
