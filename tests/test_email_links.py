"""
Subscribing and unsubscribing need a signed link that only reaches the address's own inbox.
Uses a temporary database and never sends email.
"""

import html
import re

import pytest
from fastapi.testclient import TestClient

from app import database, email_dispatcher, email_links as links, main
from app.schemas import DailyBriefGroup

ALICE = "alice+news@example.com"
BOB = "bob@example.com"
client = TestClient(main.app)


@pytest.fixture(autouse=True)
def isolated(monkeypatch, tmp_path):
    monkeypatch.setattr(database, "DATABASE_URL", "")
    monkeypatch.setattr(database, "DB_PATH", tmp_path / "subscribers.db")
    monkeypatch.setenv("EMAIL_LINK_SECRET", "test-secret")
    monkeypatch.setattr(links, "_link_sent_at", {})
    monkeypatch.setattr(links, "_visitor_requests", {})
    database.init_db()
    database.add_subscriber(ALICE)
    database.add_subscriber(BOB)


@pytest.fixture(autouse=True)
def sent(monkeypatch):
    """Replaces the real sender; collects (recipient, subject, html)."""
    outbox = []

    def fake_send(email, subject, html_content, label):
        outbox.append((email, subject, html_content))
        return True

    monkeypatch.setattr(email_dispatcher, "_send_service_email", fake_send)
    return outbox


def confirm(email, token):
    return client.post("/api/unsubscribe/confirm", params={"email": email, "token": token})


def test_form_alone_removes_nobody_and_emails_the_owner(sent):
    response = client.post("/api/unsubscribe", json={"email": ALICE})
    assert response.status_code == 200
    assert database.is_subscribed(ALICE)
    assert [s[0] for s in sent] == [ALICE]
    assert links.make_token(links.UNSUBSCRIBE, ALICE) in sent[0][2]
    assert links.make_token(links.UNSUBSCRIBE, ALICE) not in response.text


def test_form_reply_does_not_reveal_who_is_subscribed(sent):
    known = client.post("/api/unsubscribe", json={"email": ALICE})
    unknown = client.post("/api/unsubscribe", json={"email": "stranger@example.com"})
    assert (known.status_code, known.json()) == (unknown.status_code, unknown.json())
    assert [s[0] for s in sent] == [ALICE]


def test_full_flow_from_emailed_link(sent):
    client.post("/api/unsubscribe", json={"email": ALICE})
    link = html.unescape(re.search(r'href="([^"]*/api/unsubscribe\?[^"]*)"', sent[0][2]).group(1))
    page = client.get(link[link.index("/api/"):])
    assert page.status_code == 200
    assert database.is_subscribed(ALICE), "opening the link must not unsubscribe"
    assert page.headers["cache-control"] == "no-store"
    assert page.headers["referrer-policy"] == "no-referrer"

    action = html.unescape(re.search(r'action="([^"]+)"', page.text).group(1))
    done = client.post(action)
    assert done.status_code == 200
    assert not database.is_subscribed(ALICE)
    assert database.is_subscribed(BOB)
    assert sent[-1][1] == "[DailyDiff] Unsubscribe Confirmation"

    # Pressing it twice is harmless and sends nothing more
    count = len(sent)
    assert client.post(action).status_code == 200
    assert len(sent) == count


@pytest.mark.parametrize("token", ["", "wrong", "é", "0" * 64])
def test_bad_token_removes_nobody(token):
    assert client.get("/api/unsubscribe", params={"email": ALICE, "token": token}).status_code == 403
    assert confirm(ALICE, token).status_code == 403
    assert database.is_subscribed(ALICE)


def test_missing_token_or_email_is_rejected():
    assert client.get("/api/unsubscribe", params={"email": ALICE}).status_code == 403
    assert client.post("/api/unsubscribe/confirm").status_code == 403
    assert database.is_subscribed(ALICE)


def test_token_only_works_for_its_own_address():
    assert confirm(ALICE, links.make_token(links.UNSUBSCRIBE, BOB)).status_code == 403
    assert database.is_subscribed(ALICE)


def test_token_ignores_case_and_spaces():
    assert confirm(f" {ALICE.upper()} ", links.make_token(links.UNSUBSCRIBE, ALICE)).status_code == 200
    assert not database.is_subscribed(ALICE)


@pytest.mark.parametrize("secret", [None, "", "   "])
def test_missing_secret_fails_closed(monkeypatch, sent, secret):
    token = links.make_token(links.UNSUBSCRIBE, ALICE)
    if secret is None:
        monkeypatch.delenv("EMAIL_LINK_SECRET")
    else:
        monkeypatch.setenv("EMAIL_LINK_SECRET", secret)
    assert confirm(ALICE, token).status_code == 403
    assert client.post("/api/unsubscribe", json={"email": ALICE}).status_code == 503
    assert links.link_url(links.UNSUBSCRIBE, ALICE) is None
    assert database.is_subscribed(ALICE)
    assert sent == []


def test_link_emails_are_limited_per_address(monkeypatch, sent):
    for _ in range(3):
        assert client.post("/api/unsubscribe", json={"email": ALICE}).status_code == 200
    client.post("/api/unsubscribe", json={"email": BOB})
    assert [s[0] for s in sent] == [ALICE, BOB]

    now = links.time.monotonic()
    monkeypatch.setattr(links.time, "monotonic", lambda: now + links.LINK_COOLDOWN_SECONDS + 1)
    client.post("/api/unsubscribe", json={"email": ALICE})
    assert [s[0] for s in sent] == [ALICE, BOB, ALICE]


def test_failed_send_can_be_retried_at_once(monkeypatch):
    attempts = []
    monkeypatch.setattr(email_dispatcher, "_send_service_email", lambda *a: attempts.append(a) or False)
    client.post("/api/unsubscribe", json={"email": ALICE})
    client.post("/api/unsubscribe", json={"email": ALICE})
    assert len(attempts) == 2


def test_database_error_is_not_reported_as_success(monkeypatch):
    def broken(*_):
        raise RuntimeError("db down")

    monkeypatch.setattr(main, "remove_subscriber", broken)
    monkeypatch.setattr(main, "is_subscribed", broken)
    assert confirm(ALICE, links.make_token(links.UNSUBSCRIBE, ALICE)).status_code == 503
    assert client.post("/api/unsubscribe", json={"email": ALICE}).status_code == 503


def test_confirm_page_escapes_the_address():
    nasty = '"><script>alert(1)</script>@example.com'
    page = client.get("/api/unsubscribe", params={"email": nasty, "token": links.make_token(links.UNSUBSCRIBE, nasty)})
    assert page.status_code == 200
    assert "<script>" not in page.text


def test_each_newsletter_carries_only_its_own_link(monkeypatch):
    posted = []

    class Accepted:
        status_code = 201
        text = ""

    def fake_post(url, json=None, **_):
        posted.append(json)
        return Accepted()

    monkeypatch.setattr("app.config.BREVO_API_KEY", "test-key")
    monkeypatch.setattr(email_dispatcher.httpx, "post", fake_post)
    group = DailyBriefGroup(date="2026-12-21", published_at="2026-12-21T03:30:00Z", briefs=[])
    email_dispatcher.dispatch_emails([ALICE, BOB], group)

    bodies = {p["to"][0]["email"]: p["htmlContent"] for p in posted}
    assert links.make_token(links.UNSUBSCRIBE, ALICE) in bodies[ALICE] and links.make_token(links.UNSUBSCRIBE, BOB) not in bodies[ALICE]
    assert links.make_token(links.UNSUBSCRIBE, BOB) in bodies[BOB] and links.make_token(links.UNSUBSCRIBE, ALICE) not in bodies[BOB]


def test_newsletter_without_secret_points_to_the_website(monkeypatch):
    monkeypatch.delenv("EMAIL_LINK_SECRET")
    group = DailyBriefGroup(date="2026-12-21", published_at="2026-12-21T03:30:00Z", briefs=[])
    body = email_dispatcher.build_email_html(group, links.link_url(links.UNSUBSCRIBE, ALICE))
    assert "https://dailydiff.in/?mode=unsubscribe" in body
    assert "token=" not in body


# ---------------- subscribing

NEW = "new.reader@example.com"


def confirm_subscribe(email, token):
    return client.post("/api/subscribe/confirm", params={"email": email, "token": token})


def test_subscribe_form_alone_adds_nobody(sent):
    response = client.post("/api/subscribe", json={"email": NEW})
    assert response.status_code == 200
    assert not database.is_subscribed(NEW)
    assert [(s[0], s[1]) for s in sent] == [(NEW, "[DailyDiff] Confirm your subscription")]
    assert "token" not in response.text


def test_subscribe_full_flow_from_emailed_link(sent):
    client.post("/api/subscribe", json={"email": NEW})
    link = html.unescape(re.search(r'href="([^"]*/api/subscribe\?[^"]*)"', sent[0][2]).group(1))
    page = client.get(link[link.index("/api/"):])
    assert page.status_code == 200
    assert not database.is_subscribed(NEW), "opening the link must not subscribe"

    action = html.unescape(re.search(r'action="([^"]+)"', page.text).group(1))
    for _ in range(2):  # pressing it twice is harmless
        assert client.post(action).status_code == 200
    assert sorted(database.get_subscribers()) == sorted([ALICE, BOB, NEW])
    welcomes = [m for m in sent if m[1] == "[DailyDiff] You're subscribed"]
    assert [m[0] for m in welcomes] == [NEW], "one welcome email, even when confirmed twice"
    assert links.make_token(links.UNSUBSCRIBE, NEW) in welcomes[0][2]


def test_subscribe_reply_does_not_reveal_who_is_subscribed(sent):
    new = client.post("/api/subscribe", json={"email": NEW})
    existing = client.post("/api/subscribe", json={"email": ALICE})
    assert (new.status_code, new.json()) == (existing.status_code, existing.json())
    assert sent[1][:2] == (ALICE, "[DailyDiff] You're already subscribed")
    assert "token=" not in sent[1][2]


def test_subscribe_link_expires(monkeypatch):
    token = links.make_token(links.SUBSCRIBE, NEW)
    now = links.time.time()
    monkeypatch.setattr(links.time, "time", lambda: now + links.SUBSCRIBE_LINK_SECONDS + 5)
    assert confirm_subscribe(NEW, token).status_code == 403
    assert not database.is_subscribed(NEW)


def test_subscribe_expiry_cannot_be_extended():
    expires, signature = links.make_token(links.SUBSCRIBE, NEW).split(".")
    assert confirm_subscribe(NEW, f"{int(expires) + 1}.{signature}").status_code == 403


@pytest.mark.parametrize("token", ["", "wrong", "é.é", "²." + "0" * 64, "9" * 5000 + ".x", "9999999999." + "0" * 64])
def test_bad_subscribe_token_adds_nobody(token):
    assert confirm_subscribe(NEW, token).status_code == 403
    assert not database.is_subscribed(NEW)


def test_tokens_do_not_work_for_the_other_purpose():
    assert confirm_subscribe(NEW, links.make_token(links.UNSUBSCRIBE, NEW)).status_code == 403
    assert confirm(ALICE, links.make_token(links.SUBSCRIBE, ALICE)).status_code == 403
    assert not database.is_subscribed(NEW)
    assert database.is_subscribed(ALICE)


def test_subscribe_fails_closed_without_secret(monkeypatch, sent):
    token = links.make_token(links.SUBSCRIBE, NEW)
    monkeypatch.delenv("EMAIL_LINK_SECRET")
    assert client.post("/api/subscribe", json={"email": NEW}).status_code == 503
    assert confirm_subscribe(NEW, token).status_code == 403
    assert sent == []


def test_subscribe_database_error_is_not_reported_as_success(monkeypatch):
    def broken(*_):
        raise RuntimeError("db down")

    monkeypatch.setattr(main, "add_subscriber", broken)
    assert confirm_subscribe(NEW, links.make_token(links.SUBSCRIBE, NEW)).status_code == 503


def test_each_visitor_is_limited_across_both_forms(sent):
    def ask(form, i, ip):
        return client.post(f"/api/{form}", json={"email": f"r{i}@example.com"}, headers={"cf-connecting-ip": ip}).status_code

    codes = [ask("subscribe" if i % 2 else "unsubscribe", i, "203.0.113.1") for i in range(links.VISITOR_LIMIT + 1)]
    assert codes == [200] * links.VISITOR_LIMIT + [429]
    count = len(sent)
    assert ask("subscribe", 99, "203.0.113.1") == 429
    assert len(sent) == count
    assert ask("subscribe", 99, "203.0.113.2") == 200


def test_visitor_limit_resets(monkeypatch):
    assert all(links.allow_visitor("a") for _ in range(links.VISITOR_LIMIT))
    assert not links.allow_visitor("a")
    now = links.time.monotonic()
    monkeypatch.setattr(links.time, "monotonic", lambda: now + links.VISITOR_WINDOW_SECONDS + 1)
    assert links.allow_visitor("a")


def test_asking_again_too_soon_says_how_long_to_wait(monkeypatch, sent):
    now = links.time.monotonic()
    clock = [now]
    monkeypatch.setattr(links.time, "monotonic", lambda: clock[0])

    def ask(email):
        return client.post("/api/subscribe", json={"email": email}).json()["message"]

    first = {ask(NEW), ask(ALICE)}
    clock[0] = now + 200
    again = {ask(NEW), ask(ALICE)}
    clock[0] = now + links.LINK_COOLDOWN_SECONDS - 5
    last = ask(NEW)
    # One message for both: a subscriber and a stranger can't be told apart
    assert len(first) == len(again) == 1
    assert "try again in 7 minutes." in again.pop()
    assert "try again in 1 minute." in last
    assert len(sent) == 2


def test_unsubscribe_wait_does_not_reveal_who_is_subscribed():
    replies = {client.post("/api/unsubscribe", json={"email": e}).text for e in (ALICE, ALICE, NEW, NEW)}
    assert len(replies) == 1
