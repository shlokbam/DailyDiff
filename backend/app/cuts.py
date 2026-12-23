"""
What each edition cut. The run state already saves every headline the Scout found;
this turns it into small per-edition files for the website and the "Almost made it" part of the email.
"""

import json
import logging
from pathlib import Path
from typing import Any, Dict, List, Optional

from app.checks import normalize_url
from app.config import BASE_DIR, DATA_DIR, HISTORY_FILE_PATH

logger = logging.getLogger("DailyDiff.cuts")

SITE_CUTS_DIR = BASE_DIR / "frontend" / "public" / "data" / "cuts"


def _stage_items(run_state: Dict[str, Any], stage: str, key: str) -> List[Dict[str, Any]]:
    output = ((run_state.get("stages") or {}).get(stage) or {}).get("output") or {}
    return [item for item in output.get(key) or [] if item.get("title") and item.get("url")]


def cut_list(run_state: Dict[str, Any], briefs: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """Every headline found for an edition, in the order found; [] if the run saved none.

    Kept headlines carry "kept" (their position in briefs). Ones that passed the fact check
    but not the final pick carry "near".
    """
    found = _stage_items(run_state, "scout", "raw_signals")
    if not found:
        return []
    position = {normalize_url(b.get("source_url") or ""): i for i, b in enumerate(briefs)}
    verified = {normalize_url(c["url"]) for c in _stage_items(run_state, "verify", "vetted_candidates")}

    rows, seen = [], set()
    for signal in found:
        url = normalize_url(signal["url"])
        if url in seen:
            continue
        seen.add(url)
        row = {"title": signal["title"], "url": signal["url"], "source": signal.get("source") or ""}
        if url in position:
            row["kept"] = position[url]
        elif url in verified:
            row["near"] = True
        rows.append(row)
    # A published story always shows, even if its link changed after the Scout saved it
    for url, i in position.items():
        if url not in seen:
            rows.append({"title": briefs[i].get("title") or "", "url": briefs[i].get("source_url") or "", "source": "", "kept": i})
    return rows


def email_extras(run_state: Dict[str, Any], briefs: List[Dict[str, Any]]) -> Dict[str, Any]:
    """How many headlines were found and which ones nearly made it. Empty when unknown."""
    rows = cut_list(run_state, briefs)
    if not rows:
        return {}
    return {"found": len(rows), "near_misses": [{"title": r["title"], "url": r["url"]} for r in rows if r.get("near")]}


def export_cuts(state_dir: Optional[Path] = None, history_path: Optional[Path] = None, out_dir: Optional[Path] = None) -> int:
    """Writes one file per published edition that has a saved run. Returns how many were written."""
    state_dir = state_dir or DATA_DIR / "runs" / "state"
    out_dir = out_dir or SITE_CUTS_DIR
    editions = {e["date"]: e for e in json.loads((history_path or HISTORY_FILE_PATH).read_text(encoding="utf-8"))}
    out_dir.mkdir(parents=True, exist_ok=True)
    written = 0
    for path in sorted(state_dir.glob("*.json")):
        try:
            run_state = json.loads(path.read_text(encoding="utf-8"))
            edition = editions.get(run_state["date"])
            rows = cut_list(run_state, edition["briefs"]) if edition else []
        except (OSError, ValueError, KeyError, TypeError, AttributeError) as e:
            logger.warning(f"Skipping unreadable run state {path.name}: {e}")
            continue
        if rows:
            text = json.dumps(rows, ensure_ascii=False, separators=(",", ":"))
            (out_dir / f"{edition['date']}.json").write_text(text, encoding="utf-8")
            written += 1
    return written


if __name__ == "__main__":
    print(f"Wrote cut lists for {export_cuts()} editions")
