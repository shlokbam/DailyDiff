"""What was cut (for the site and the email) and what the emails and account pages contain. No network."""

import json
from unittest.mock import patch

import pytest

import run_agent
from app import email_links as links
from app.cuts import cut_list, email_extras, export_cuts
from app.email_templates import account_email, edition_email, edition_subject
from app.schemas import DailyBriefGroup, EditionEmail


def brief(title="Trivy vs. Grype", url="https://example.com/kept", **extra):
    return {"category": "Cool Tool", "title": title, "description": "**A clear lead sentence.** More text.", "why_it_matters": "It saves time.",
            "who_cares": "Developers.", "verdict": "INTEGRATE", "source_url": url, **extra}


def signal(name, url=None):
    return {"title": name, "url": url or f"https://example.com/{name}", "source": "GitHub"}


def run_state(date="2026-12-21"):
    return {"date": date, "stages": {
        "scout": {"status": "done", "output": {"raw_signals": [signal("cut"), signal("kept", "https://example.com/kept/?utm_source=x"), signal("near")]}},
        "verify": {"status": "done", "output": {"vetted_candidates": [signal("kept"), signal("near")]}},
    }}


def edition(**extra):
    return EditionEmail(**{"date": "2026-12-21", "published_at": "2026-12-21T03:30:00Z", "briefs": [brief()], **extra})


# ---------------- what was cut

def test_cut_list_marks_kept_and_near():
    rows = cut_list(run_state(), [brief()])
    assert [(r["title"], r.get("kept"), r.get("near")) for r in rows] == [("cut", None, None), ("kept", 0, None), ("near", None, True)]


def test_every_published_story_is_listed_even_if_its_link_changed():
    rows = cut_list(run_state(), [brief(), brief("Moved", "https://elsewhere.dev/x")])
    assert sorted(r["kept"] for r in rows if "kept" in r) == [0, 1]


@pytest.mark.parametrize("state", [{}, {"stages": {}}, {"stages": {"scout": {"status": "failed", "reason": "x"}}}])
def test_unknown_cuts_are_left_out(state):
    assert cut_list(state, [brief()]) == []
    assert email_extras(state, [brief()]) == {}


def test_export_skips_unpublished_and_broken_runs(tmp_path):
    states, out = tmp_path / "state", tmp_path / "cuts"
    states.mkdir()
    (states / "2026-12-21.json").write_text(json.dumps(run_state()))
    (states / "2026-12-22.json").write_text(json.dumps(run_state("2026-12-22")))
    (states / "2026-12-23.json").write_text("{half a file")
    (tmp_path / "history.json").write_text(json.dumps([{"date": "2026-12-21", "briefs": [brief()]}, {"date": "2026-12-23", "briefs": [brief()]}]))
    assert export_cuts(states, tmp_path / "history.json", out) == 1
    assert [p.name for p in out.iterdir()] == ["2026-12-21.json"]


# ---------------- sending them to the backend

def test_runner_sends_the_counts(tmp_path, monkeypatch):
    monkeypatch.setenv("BACKEND_API_URL", "https://api.test")
    state = {**run_state(), "email": {"status": "not_started", "attempts": 0, "last_error": None}}
    with patch("run_agent.httpx.get") as get, patch("run_agent.httpx.post") as post:
        get.return_value.status_code = post.return_value.status_code = 200
        assert run_agent.deliver_email(state, tmp_path, {"date": "2026-12-21", "published_at": "p", "briefs": [brief()]})
    sent = post.call_args.kwargs["json"]
    assert (sent["found"], [m["title"] for m in sent["near_misses"]]) == (3, ["near"])
    EditionEmail(**sent)
    DailyBriefGroup(**sent)  # a backend from before this change still accepts it


# ---------------- the edition email

def test_subject():
    assert edition_subject(edition(found=53)) == "53 found, 1 kept: Trivy vs. Grype"
    assert edition_subject(edition()) == "1 kept: Trivy vs. Grype"
    assert edition_subject(edition(briefs=[])) == "DailyDiff for Monday 21 December 2026"


def test_subject_is_always_one_line():
    assert "\n" not in edition_subject(edition(briefs=[brief("Two\r\nBcc: x@example.com")]))


def test_edition_email_shows_what_was_kept_and_nearly_kept():
    body = edition_email(edition(found=53, near_misses=[{"title": "So close", "url": "https://example.com/near"}]), "https://api.test/u?email=a&token=t")
    for text in ("53 found. 1 kept.", "Trivy vs. Grype", "A clear lead sentence.", "Use it.", "Almost made it", "So close", "See all 52 headlines we cut",
                 "https://api.test/u?email=a&amp;token=t", "prefers-color-scheme:dark"):
        assert text in body, text


def test_edition_email_without_cut_data():
    body = edition_email(edition())
    assert "1 kept." in body and "Almost made it" not in body and "None" not in body


def test_edition_email_escapes_scraped_text_and_drops_unsafe_links():
    nasty = '<img src=x onerror="alert(1)">'
    body = edition_email(edition(briefs=[brief(nasty, "javascript:alert(1)", why_it_matters=nasty, who_cares=nasty, verdict=nasty)],
                                 near_misses=[{"title": nasty, "url": "javascript:alert(2)"}]))
    assert "<img" not in body and "javascript:" not in body


# ---------------- account emails and pages

def test_account_email_escapes_the_address():
    body = account_email("Confirm", '"><script>@example.com', True, "Text", "Go", "https://api.test/?a=1&b=2")
    assert "<script>" not in body and 'href="https://api.test/?a=1&amp;b=2"' in body


def test_unsubscribe_page_offers_to_stay():
    page = links.confirm_page(links.UNSUBSCRIBE, "a@example.com", "t")
    assert "Stay subscribed" in page and 'method="post"' in page
