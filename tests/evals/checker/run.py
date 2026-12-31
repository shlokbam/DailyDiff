"""Recall and precision of the real Checker (Newsroom._correct) on the labelled sentences: 100 easy or 50 hard ones. Only the reviewer model answers, no backup.
A sentence counts as flagged when the Checker changes or removes it. Run: PYTHONPATH=backend python tests/evals/checker/run.py 1 (add: hard)"""
import json, random, subprocess, sys, time
from collections import Counter, defaultdict
from datetime import datetime
from pathlib import Path
from app.team import desk as D
from app.team.newsroom import Newsroom, _plain

HERE = Path(__file__).parent
HARD = "hard" in sys.argv
OUT = HERE / "results" / f"{'hard' if HARD else 'run'}_{sys.argv[1]}.json"
MOST = 5  # sentences in one question, like a real story

def score(rows, done):
    n = Counter((r["label"], done[str(r["id"])]["flagged"]) for r in rows)
    caught, missed, alarms, kept = n["wrong", True], n["wrong", False], n["correct", True], n["correct", False]
    return {"caught": caught, "missed": missed, "false_alarms": alarms, "kept": kept,
            "recall": round(caught / (caught + missed), 3), "precision": round(caught / (caught + alarms), 3) if caught + alarms else None}

def main():
    rows, pages = json.load(open(HERE / ("hard_key.json" if HARD else "answer_key.json"))), {p["url"]: p for p in json.load(open(HERE / ("hard_pages.json" if HARD else "pages.json")))}
    OUT.parent.mkdir(exist_ok=True)
    saved = json.load(open(OUT)) if OUT.exists() else {"started": datetime.now().isoformat(timespec="minutes"), "model": D.SECOND_MODEL, "done": {}, "splits": 0, "calls": 0}
    every = D.get_models
    D.get_models = lambda t=0.0: [m for m in every(t) if m[0] == D.SECOND_MODEL]
    D.MAX_SECONDS = 3 * 3600
    groups = defaultdict(list)
    for r in rows:
        groups[r["url"]].append(r)
    todo = []
    for url, g in groups.items():
        random.Random(url).shuffle(g)  # the file lists the correct ones first
        half = len(g) if len(g) <= MOST else (len(g) + 1) // 2
        todo += [g[:half]] + ([g[half:]] if g[half:] else [])
    while todo:
        g = todo.pop(0)
        if all(str(r["id"]) in saved["done"] for r in g):
            continue
        page, desk, raw = pages[g[0]["url"]], D.Desk(max_calls=6), {}
        desk._used, desk._resting = main.used, {}
        ask = desk.ask
        def keep_answer(*a, **k):
            answer = ask(*a, **k)
            raw.update({str(x.get("id")): x for x in answer if isinstance(x, dict)})
            return answer
        desk.ask = keep_answer
        team = Newsroom([{"title": page["title"], "url": page["url"], "source": page["source"]}], desk)
        story = team.stories[0]
        team.pages = {story["id"]: page["page"]}
        story["sentences"] = [{"kind": "fact", "text": r["sentence"], "quote": r["quote"], "around": r["around"], "ref": r["id"]} for r in g]
        story["problems"] = []
        for attempt in range(4):
            try:
                team._correct(story); break
            except D.NoModel as error:
                print("waiting:", str(error)[:160], flush=True); desk._resting = {}; time.sleep(65)
        else:
            sys.exit("qwen is not available. Run the same command later: it continues from here.")
        saved["calls"] += desk.calls
        if "The Checker did not check this text" in story.get("problems", []):
            if len(g) == 1:
                sys.exit(f"no usable answer for sentence {g[0]['id']}")
            saved["splits"] += 1; todo[:0] = [g[:len(g) // 2], g[len(g) // 2:]]
            continue
        after = {s["ref"]: s["text"] for s in story["sentences"]}
        for n, r in enumerate(g):
            text = after.get(r["id"])
            saved["done"][str(r["id"])] = {"flagged": text is None or _plain(text) != _plain(r["sentence"]), "result": text, "answer": raw.get(str(n))}
        json.dump(saved, open(OUT, "w"), ensure_ascii=False, indent=1)
        print(len(saved["done"]), "of", len(rows), flush=True)
    done = saved["done"]
    saved["score"] = score(rows, done)
    saved["by_mistake"] = {m: sum(done[str(r["id"])]["flagged"] for r in rows if r["mistake"] == m) for m in ("side", "bigger", "condition", "claim", "unsupported")}
    saved["finished"] = datetime.now().isoformat(timespec="minutes")
    saved["code"] = subprocess.run("echo 560170f; git diff 560170f -- backend ':!backend/app/made.py' ':!backend/app/email_links.py' ':!backend/app/email_templates.py' | shasum | cut -c1-10", shell=True, capture_output=True, text=True).stdout.split()
    json.dump(saved, open(OUT, "w"), ensure_ascii=False, indent=1)
    print(json.dumps(saved["score"]), saved["by_mistake"], "calls", saved["calls"], "splits", saved["splits"])
    for r in rows:
        d = done[str(r["id"])]
        if d["flagged"] != (r["label"] == "wrong"):
            print("\nMISSED" if r["label"] == "wrong" else "\nFALSE ALARM", r["id"], r["mistake"] or "", "|", r["sentence"], "\n  ->", d["result"], "\n  ", json.dumps(d["answer"], ensure_ascii=False)[:420])
main.used = defaultdict(__import__("collections").deque)
main()
