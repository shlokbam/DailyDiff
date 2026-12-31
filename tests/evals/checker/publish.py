"""Writes the finished rounds to the website: python tests/evals/checker/publish.py. The page has no numbers of its own."""
import json
from pathlib import Path
HERE = Path(__file__).parent
# What happened to the hard answers before the Checker saw them, see build_hard.py
REVIEW = {"agreed": 34, "replaced": 4, "reworded": 1}

def publish(key, results, name, review=None):
    rows = json.load(open(HERE / key))
    runs = [r for r in (json.load(open(f)) for f in sorted((HERE / "results").glob(results))) if r.get("finished")]
    assert runs and len({str(r["code"]) for r in runs}) == 1, "The rounds must test the same Checker code"
    out = {
        "model": runs[0]["model"],
        "rounds": [{"date": r["finished"][:10], "calls": r["calls"], **r["score"]} for r in runs],
        "sentences": [{**{k: r[k] for k in ("id", "sentence", "quote", "title", "url", "source", "label", "mistake")},
                       "rounds": [{"flagged": run["done"][str(r["id"])]["flagged"], "result": run["done"][str(r["id"])]["result"]} for run in runs]} for r in rows],
    }
    if review:
        out["review"] = {**review, "real": sum(r["origin"] == "real" for r in rows)}
    json.dump(out, open(HERE.parents[2] / "frontend/public" / name, "w"), ensure_ascii=False, separators=(",", ":"))
    print(name, len(runs), "rounds,", len(rows), "sentences", out.get("review", ""))

publish("answer_key.json", "run_*.json", "checker_eval.json")
publish("hard_key.json", "hard_*.json", "checker_hard.json", REVIEW)
