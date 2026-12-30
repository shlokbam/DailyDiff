"""
How each edition was made, for the "How it's made" page: which stories reached the Checker,
what every agent decided about them, and the numbers of the run.

Reads the saved notebook (data/runs/state) and run record (data/runs) of editions the team finished by itself.
"""

import json
import logging
import re
from pathlib import Path
from typing import Any, Dict, List, Optional

from app.checks import normalize_url
from app.config import BASE_DIR, DATA_DIR, HISTORY_FILE_PATH

logger = logging.getLogger("DailyDiff.made")

SITE_MADE_DIR = BASE_DIR / "frontend" / "public" / "data" / "made"

# How a line in the notebook starts -> what the page says
NOTES = [
    ("accepted '", "Accepted it"), ("kept '", "Kept it"), ("picked '", "Picked it"), ("wrote '", "Wrote it"), ("rewrote '", "Rewrote it"),
    ("rewrote why it matters for '", "Rewrote why it matters"), ("objected to '", "Objected"), ("approved '", "Approved it"),
    ("sent back '", "Sent it back for a rewrite"), ("replaced it with '", "Used it as a spare"),
]


def _short(text: str, limit: int = 180) -> str:
    text = " ".join(str(text or "").split())
    return text if len(text) <= limit else text[:limit].rsplit(" ", 1)[0].rstrip(",;:") + "…"


# Objections as the code writes them -> words for readers; the ones about a sentence become changes instead
PLAIN = {
    "There is no supported reason to read it": "The “why it matters” line has no proof.",
    "why_it_matters repeats the description": "The “why it matters” line repeats the story.",
    "Too little of the text was left": "Too few sentences were left.",
    "The first sentence, which gives the news itself, was removed. Write it again from a line that is in the article": "The sentence with the news itself was removed.",
}
NO_QUOTE = re.compile(r'The quote for "(.+?)" is not in the article: ".*?(?:"(?=;|$)|$)')
NOT_SAID = re.compile(r'(?:The article does not support|A number is not in the article): "(.+?)(?:"(?=;|$)|$)')


def _plain(why: str) -> str:
    for ours, plain in PLAIN.items():
        why = why.replace(ours, plain)
    return _short(why.strip("; "))


def _notes(log: List[dict], titles: List[str]) -> Dict[str, List[dict]]:
    """Each story's own lines: who, what they did, why, and the sentences changed ([before, after]; after is None when removed)."""
    notes: Dict[str, List[dict]] = {title: [] for title in titles}
    corrected: List[list] = []  # these lines name the sentence, not the story; the Checker's verdict on the story follows them
    for line in log:
        agent, did, why = line["agent"], line["did"], line.get("why") or ""
        if did.startswith("corrected '"):
            before = did[len("corrected '"):-1]
            corrected.append([_short(before + " …", 139) if len(before) >= 140 else before, why])  # the notebook cuts it at 140
            continue
        title = next((t for t in titles if f"'{t}'" in did), None)
        if title is None:
            continue
        if did.startswith("rejected '"):
            said = "Rejected it" if agent == "Checker" else "Dropped it"
            why = why.removeprefix("its text could not be proven: ")
        else:
            said = next((text for start, text in NOTES if did.startswith(start)), None)
        if not said:
            continue
        changes = []
        if said in ("Approved it", "Objected"):
            if corrected:
                notes[title].append({"who": agent, "did": "Corrected it", "why": "", "changes": corrected})
            corrected = []
        if said in ("Wrote it", "Rewrote it", "Rewrote why it matters"):
            changes = [[text, None] for text in NO_QUOTE.findall(why)]
            why = NO_QUOTE.sub("", why)
        elif said == "Objected":
            changes = [[text, None] for text in NOT_SAID.findall(why)]
            why = NOT_SAID.sub("", NO_QUOTE.sub("", why))
        elif said == "Approved it":
            why = ""
        notes[title].append({"who": agent, "did": said, "why": _plain(why), "changes": changes})
    return notes


def _proof(stories: List[dict]) -> Optional[Dict[str, str]]:
    """The published sentence whose wording is easiest to recognise in its quote."""
    def words(text: str) -> set:
        return set(re.findall(r"\w{4,}", text.lower()))
    pairs = [(s["text"], s["quote"]) for story in stories for s in story.get("sentences") or []
             if s.get("kind") == "fact" and 40 <= len(s.get("quote") or "") <= 200 and len(s.get("text") or "") <= 190]
    if not pairs:
        return None
    text, quote = max(pairs, key=lambda p: len(words(p[0]) & words(p[1])) / max(1, len(words(p[0]) | words(p[1]))))
    return {"text": text, "quote": quote}


def made(run_state: Dict[str, Any], run: Dict[str, Any], briefs: List[Dict[str, Any]]) -> Dict[str, Any]:
    """{} when the team didn't write this edition by itself."""
    team = run_state.get("team") or {}
    stories = [s for s in team.get("stories") or [] if s.get("title") and s.get("url")]
    published = {normalize_url(b.get("source_url") or "") for b in briefs}
    approved = {normalize_url(s["url"]) for s in stories if s.get("status") == "approved"}
    if not published or not published <= approved:
        return {}
    notes = _notes(team.get("log") or [], [s["title"] for s in stories])
    chosen = ((run_state.get("stages") or {}).get("skeptic") or {}).get("output") or {}
    scores = {normalize_url(c["url"]): c.get("score") for key in ("candidates", "reserve_candidates") for c in chosen.get(key) or [] if c.get("url")}
    rows = []
    for story in stories:
        mine = notes[story["title"]]
        said = [note["did"] for note in mine]
        out = normalize_url(story["url"]) in published
        verdict = next((did for did in said if did in ("Approved it", "Objected")), None)
        rows.append({
            "title": story["title"], "url": story["url"], "source": story.get("source") or "",
            "accepted": "Accepted it" in said or "Kept it" in said,
            "picked": "Picked it" in said, "spare": "Used it as a spare" in said, "first": verdict == "Approved it",
            "published": out, "score": scores.get(normalize_url(story["url"])), "notes": mine,
            "text": [{"text": s["text"], "quote": s["quote"]} for s in story.get("sentences") or []] if out else [],
        })
    counts = run.get("counts") or {}
    return {
        "date": run_state["date"], "found": counts.get("raw_signals"), "fresh": counts.get("after_dedup"),
        "answers": sum((run.get("models_used") or {}).values()), "ai_seconds": round(sum((run.get("durations_seconds") or {}).values())),
        "seconds": run.get("seconds"), "second_batch": bool(team.get("second_batch")),
        "proof": _proof([s for s in stories if normalize_url(s["url"]) in published]), "stories": rows,
    }


def export_made(runs_dir: Optional[Path] = None, history_path: Optional[Path] = None, out_dir: Optional[Path] = None) -> List[str]:
    """Writes one file per edition and index.json with their dates, newest first. Returns the dates."""
    runs_dir = runs_dir or DATA_DIR / "runs"
    out_dir = out_dir or SITE_MADE_DIR
    editions = {e["date"]: e["briefs"] for e in json.loads((history_path or HISTORY_FILE_PATH).read_text(encoding="utf-8"))}
    out_dir.mkdir(parents=True, exist_ok=True)
    dates = []
    for path in sorted((runs_dir / "state").glob("*.json"), reverse=True):
        try:
            run_state = json.loads(path.read_text(encoding="utf-8"))
            if run_state.get("date") not in editions or not run_state.get("team"):
                continue
            run = json.loads((runs_dir / path.name).read_text(encoding="utf-8"))
            page = made(run_state, run, editions[run_state["date"]])
        except (OSError, ValueError, KeyError, TypeError, AttributeError) as e:
            logger.warning(f"Skipping unreadable run {path.name}: {e}")
            continue
        if page and page["found"]:
            (out_dir / path.name).write_text(json.dumps(page, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
            dates.append(page["date"])
    (out_dir / "index.json").write_text(json.dumps(dates), encoding="utf-8")
    return dates


if __name__ == "__main__":
    print(f"Wrote how it was made for {len(export_made())} editions")
