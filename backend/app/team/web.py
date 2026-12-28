"""
Reads a story's page. Links come from places anyone can post to, so only public HTTPS addresses are ever opened.
"""

import ipaddress
import logging
import re
import socket
from typing import Optional
from urllib.parse import urljoin, urlparse

import httpx
from bs4 import BeautifulSoup

from app.guard import strip_instructions

logger = logging.getLogger("DailyDiff.team")

MAX_BYTES = 1_000_000
MAX_TEXT = 60_000
FIRST_LOOK = 2400
PASSAGE = 600


def is_public(url: str) -> bool:
    try:
        parts = urlparse(url)
        if parts.scheme != "https" or not parts.hostname or parts.port not in (None, 443) or parts.username:
            return False
        found = socket.getaddrinfo(parts.hostname, 443, proto=socket.IPPROTO_TCP)
        return bool(found) and all(ipaddress.ip_address(info[4][0].split("%")[0]).is_global for info in found)
    except (OSError, ValueError):
        return False


def _get(url: str) -> Optional[httpx.Response]:
    """A readable page, or None. Every redirect is checked too, and downloads stop at 1 MB. A timeout gets one more try."""
    retried = False
    for _ in range(5):
        if not is_public(url):
            return None
        try:
            with httpx.stream("GET", url, headers={"User-Agent": "DailyDiff-Agent"}, timeout=12) as response:
                if response.is_redirect:
                    url = urljoin(url, response.headers.get("location", ""))
                    continue
                kind = response.headers.get("content-type", "")
                if response.status_code != 200 or not re.search(r"text|json|xml", kind):
                    return None
                body = b""
                for chunk in response.iter_bytes():
                    body += chunk
                    if len(body) >= MAX_BYTES:
                        break
                return httpx.Response(200, headers={"content-type": kind}, content=body, request=httpx.Request("GET", url))
        except Exception as error:
            logger.info(f"Could not open {url}: {error}")
            if retried or not isinstance(error, httpx.TransportError):
                return None
            retried = True
    return None


def _tidy(text: str) -> str:
    lines = (" ".join(line.split()) for line in strip_instructions(text).splitlines())
    return "\n".join(line for line in lines if line)[:MAX_TEXT]


def markdown_text(text: str) -> str:
    text = re.sub(r"<!--.*?(?:-->|\Z)", "", text, flags=re.DOTALL)
    text = re.sub(r"!\[[^\]]*\]\([^)]*\)", "", text)  # images and badges
    text = re.sub(r"\[([^\[\]]*)\]\([^)]*\)", r"\1", text)
    return _tidy(re.sub(r"</?[a-zA-Z][^>]*>", " ", text))


def _drop_menus(body) -> None:
    """Removes site menus, tables of contents and forms, which can fill the whole first look at a page."""
    full = len(body.get_text(strip=True))
    menus = body.find_all(["nav", "aside", "footer", "form", "button"])
    for tag in body.find_all(["ul", "ol", "div"]):
        links = tag.find_all("a")
        if len(links) >= 4 and sum(len(a.get_text(strip=True)) for a in links) > 0.8 * len(tag.get_text(strip=True)):
            menus.append(tag)
    if full - sum(len(t.get_text(strip=True)) for t in menus if not any(p in menus for p in t.parents)) < 300:
        return  # the page is mostly links, so they are the content
    for tag in menus:
        tag.extract()


def html_text(page: str) -> str:
    soup = BeautifulSoup(page, "html.parser")
    for tag in soup(["script", "style", "meta", "noscript", "svg", "template"]):
        tag.decompose()
    body = soup.find("article") or soup.find("main") or soup
    if len(body.get_text(strip=True)) < 300:
        body = soup
    _drop_menus(body)
    for tag in body.find_all(["p", "li", "h1", "h2", "h3", "h4", "pre", "tr", "br", "div"]):
        tag.append("\n")
    return _tidy(body.get_text(" "))


def read_page(url: str) -> str:
    """The page's visible text, or "" when it can't be read. A GitHub project gives its README."""
    repo = re.fullmatch(r"https://github\.com/([\w.-]+/[\w.-]+?)(?:\.git)?/?", url or "")
    if repo:
        for branch in ("main", "master"):
            response = _get(f"https://raw.githubusercontent.com/{repo[1]}/{branch}/README.md")
            if response and response.text.strip():
                return markdown_text(response.text)
    response = _get(url)
    if not response:
        return ""
    return html_text(response.text) if "html" in response.headers["content-type"] else markdown_text(response.text)


def find(text: str, words: str) -> str:
    """The best matching line and what follows it, or ""."""
    wanted = {w for w in re.findall(r"[a-z0-9][a-z0-9.+#-]{2,}", str(words).lower())} - {"the", "and", "for", "with", "that", "this", "how", "are", "your", "from", "you"}
    lines, top, at = text.splitlines(), 0, None
    for i, line in enumerate(lines):
        score = sum(word in line.lower() for word in wanted)
        if score > top:
            top, at = score, i
    return "" if at is None else "\n".join(lines[at:at + 8])[:PASSAGE]
