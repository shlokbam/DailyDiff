from datetime import datetime, timezone, timedelta
import pytest
from unittest.mock import patch, MagicMock
from app.agents.scout import parse_feed_content, scout_github_releases, scout_github, scout_hacker_news

SAMPLE_ATOM_FEED = b"""<?xml version="1.0" encoding="utf-8"?>
<feed xmlns="http://www.w3.org/2005/Atom">
  <title>Product Hunt Daily</title>
  <link href="https://www.producthunt.com/"/>
  <updated>2026-10-12T00:00:00Z</updated>
  <id>tag:producthunt.com,2026:feed</id>
  <entry>
    <title>DevToolX - Local LLM Manager</title>
    <link href="https://www.producthunt.com/posts/devtoolx"/>
    <id>tag:producthunt.com,2026:post:12345</id>
    <updated>2026-10-12T00:00:00Z</updated>
    <summary>A fast desktop UI to organize local models on your device.</summary>
  </entry>
</feed>
"""

SAMPLE_RSS_FEED = b"""<?xml version="1.0" encoding="UTF-8"?>
<rss version="2.0">
  <channel>
    <title>Dev.to Articles</title>
    <link>https://dev.to</link>
    <description>Recent posts on Dev.to</description>
    <item>
      <title>Understanding Modern Concurrency in Python</title>
      <link>https://dev.to/user/concurrency-guide</link>
      <description><![CDATA[A practical deep dive into async programming and thread pools.]]></description>
      <pubDate>Mon, 12 Oct 2026 00:00:00 GMT</pubDate>
    </item>
  </channel>
</rss>
"""

def test_atom_feed_parsing_yields_signal():
    signals = parse_feed_content(SAMPLE_ATOM_FEED, "Product Hunt")
    assert len(signals) == 1, f"Expected exactly 1 signal, got {len(signals)}"
    sig = signals[0]
    assert sig["source"] == "Product Hunt"
    assert sig["title"] == "DevToolX - Local LLM Manager"
    assert sig["url"] == "https://www.producthunt.com/posts/devtoolx"
    assert "local models" in sig["description"]

def test_rss_feed_parsing_yields_signal():
    signals = parse_feed_content(SAMPLE_RSS_FEED, "Dev.to")
    assert len(signals) == 1, f"Expected exactly 1 signal, got {len(signals)}"
    sig = signals[0]
    assert sig["source"] == "Dev.to"
    assert sig["title"] == "Understanding Modern Concurrency in Python"
    assert sig["url"] == "https://dev.to/user/concurrency-guide"
    assert "async programming" in sig["description"]

def test_null_release_body_is_safe():
    """Verify that a GitHub release with a null body does not crash."""
    mock_resp = MagicMock()
    mock_resp.status_code = 200
    mock_resp.json.return_value = [
        {
            "tag_name": "v1.0.0",
            "name": "Release v1.0.0",
            "html_url": "https://github.com/example/repo/releases/v1.0.0",
            "published_at": (datetime.now(timezone.utc) - timedelta(days=1)).strftime("%Y-%m-%dT%H:%M:%SZ"),
            "body": None,  # Null body
        }
    ]
    with patch("httpx.Client") as mock_client_cls:
        client_instance = mock_client_cls.return_value.__enter__.return_value
        client_instance.get.return_value = mock_resp
        releases = scout_github_releases(days_ago=10)
        assert len(releases) > 0
        assert "Details: ..." in releases[0]["description"]


def test_github_signal_has_full_name_and_created_filter():
    mock_resp = MagicMock()
    mock_resp.status_code = 200
    mock_resp.json.return_value = {
        "items": [
            {
                "id": 1,
                "name": "r",
                "full_name": "o/r",
                "html_url": "https://github.com/o/r",
                "description": "d",
                "stargazers_count": 5,
                "forks_count": 1,
                "language": "Python",
            }
        ]
    }
    with patch("httpx.Client") as mock_client_cls:
        client_instance = mock_client_cls.return_value.__enter__.return_value
        client_instance.get.return_value = mock_resp
        signals = scout_github(days_ago=2)
        assert signals[0]["full_name"] == "o/r"
        called_urls = [call.args[0] for call in client_instance.get.call_args_list if call.args]
        assert any("created:" in url for url in called_urls)



def test_hacker_news_description_has_no_unverifiable_score_claim():
    """The Verifier rejects 'top story (Score: N)' because the linked page never states it; describe HN items by title."""
    top = MagicMock(status_code=200)
    top.json.return_value = [101]
    item = MagicMock(status_code=200)
    item.json.return_value = {"title": "Protecting SSH Keys with macOS Secure Enclave", "url": "https://example.com/ssh", "score": 221}
    with patch("httpx.Client") as mock_client_cls:
        client_instance = mock_client_cls.return_value.__enter__.return_value
        client_instance.get.side_effect = [top, item]
        stories = scout_hacker_news()
    assert stories[0]["description"] == "Protecting SSH Keys with macOS Secure Enclave"
    assert "Score" not in stories[0]["description"]


def test_hacker_news_skips_links_we_cannot_read():
    links = {1: "https://twitter.com/a/status/1", 2: "https://www.nytimes.com/a", 3: "https://netflix.com/x.com", 4: "https://x.com/a", 5: "https://b.io"}

    def get(url, **kw):
        sid = int(url.rsplit("/", 1)[1].split(".")[0]) if "/item/" in url else None
        return MagicMock(status_code=200, json=lambda: {"title": f"T{sid}", "url": links[sid]} if sid else list(links))
    with patch("httpx.Client") as client:
        client.return_value.__enter__.return_value.get.side_effect = get
        assert [s["title"] for s in scout_hacker_news()] == ["T3", "T5"]


def test_old_posts_are_left_out_when_asked():
    from datetime import datetime, timedelta, timezone
    from email.utils import format_datetime
    now = datetime.now(timezone.utc)
    item = "<item><title>{0}</title><link>https://a.io/{0}</link>{1}</item>"
    feed = "<rss><channel>" + "".join([
        item.format("new", f"<pubDate>{format_datetime(now - timedelta(days=1))}</pubDate>"),
        item.format("old", f"<pubDate>{format_datetime(now - timedelta(days=9))}</pubDate>"),
        item.format("undated", "")]) + "</channel></rss>"
    assert [s["title"] for s in parse_feed_content(feed.encode(), "Blog", max_age_days=3)] == ["new", "undated"]
    assert len(parse_feed_content(feed.encode(), "Blog")) == 3
    atom = f'<feed xmlns="http://www.w3.org/2005/Atom"><entry><title>x</title><link href="https://a.io/x"/><published>{(now - timedelta(days=9)).isoformat()}</published><updated>{now.isoformat()}</updated></entry></feed>'
    assert parse_feed_content(atom.encode(), "Blog", max_age_days=3) == []


def test_same_link_from_two_sources_is_kept_once():
    from app.agents import scout
    one = [{"source": "Hacker News", "title": "A", "url": "https://a.io/", "description": "A"}]
    two = [{"source": "Show HN", "title": "A", "url": "https://a.io", "description": "A"}]
    with patch.multiple(scout, scout_github=lambda d: [], scout_hacker_news=lambda: one, scout_show_hn=lambda: two, scout_real_python=lambda d: [], scout_github_releases=lambda d: [], fetch_rss=lambda *a, **k: []):
        assert scout.scout_ecosystem_node({})["raw_signals"] == one
