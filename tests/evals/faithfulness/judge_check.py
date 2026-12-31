"""Can DeepEval's faithfulness metric be trusted with this judge? It scores the 50 hard sentences whose answers we know.
A sentence counts as flagged when its score is below 1. Every answer is saved, so the same command continues after a stop.
Run: PYTHONPATH=backend python tests/evals/faithfulness/judge_check.py cache.json (the cache holds article text: keep it out of the repo)"""
import hashlib, json, os, random, sys, time
from collections import Counter
from pathlib import Path
os.environ["DEEPEVAL_TELEMETRY_OPT_OUT"] = "YES"
import httpx
from deepeval.metrics import FaithfulnessMetric
from deepeval.models.base_model import DeepEvalBaseLLM
from deepeval.test_case import LLMTestCase
from app.config import MISTRAL_API_KEY

HERE = Path(__file__).parent
CACHE = Path(sys.argv[1])
MODEL = "ministral-14b-2512"  # neither the Writer nor the Checker
GAP = 31  # seconds: the free plan allows 2 requests a minute

class Judge(DeepEvalBaseLLM):
    def __init__(self):
        self.saved = json.load(open(CACHE)) if CACHE.exists() else {}
        self.last = 0.0
    def load_model(self):
        return self
    def get_model_name(self):
        return MODEL
    def generate(self, prompt: str) -> str:
        key = hashlib.sha256(prompt.encode()).hexdigest()
        if key in self.saved:
            return self.saved[key]
        for _ in range(8):
            time.sleep(max(0, self.last + GAP - time.time()))
            self.last = time.time()
            try:
                r = httpx.post("https://api.mistral.ai/v1/chat/completions", headers={"Authorization": f"Bearer {MISTRAL_API_KEY}"}, timeout=120,
                               json={"model": MODEL, "messages": [{"role": "user", "content": prompt}], "temperature": 0, "max_tokens": 8000, "response_format": {"type": "json_object"}})
            except httpx.HTTPError as error:
                print("retry:", type(error).__name__, flush=True); continue
            if r.status_code == 200 and r.json()["choices"][0]["finish_reason"] == "stop":
                self.saved[key] = r.json()["choices"][0]["message"]["content"]
                json.dump(self.saved, open(CACHE, "w"))
                return self.saved[key]
            print("retry:", r.status_code, r.text[:120] if r.status_code != 200 else "answer cut off", flush=True)
        sys.exit("The judge is not answering. Run the same command later: it continues from here.")
    async def a_generate(self, prompt: str) -> str:
        return self.generate(prompt)

def main():
    rows = json.load(open(HERE.parent / "checker/hard_key.json"))
    pages = {p["url"]: p["page"] for p in json.load(open(HERE.parent / "checker/hard_pages.json"))}
    random.Random(1).shuffle(rows)  # so an unfinished run is still a fair sample
    judge, out = Judge(), []
    for r in rows:
        metric = FaithfulnessMetric(model=judge, include_reason=False, async_mode=False, penalize_ambiguous_claims=True)
        try:
            metric.measure(LLMTestCase(input=r["title"], actual_output=r["sentence"], retrieval_context=[pages[r["url"]]]), _show_indicator=False)
        except ValueError as error:  # an answer that isn't usable JSON
            print("no usable answer for", r["id"], str(error)[:100], flush=True); continue
        out.append({"id": r["id"], "label": r["label"], "origin": r["origin"], "flagged": metric.score < 1, "score": metric.score, "claims": len(metric.claims),
                    "why": [v.reason for v in metric.verdicts if v.reason]})
        agreed = sum(o["flagged"] == (o["label"] == "wrong") for o in out)
        print(len(out), "of", len(rows), "agrees on", agreed, flush=True)
        json.dump({"model": MODEL, "sentences": out}, open(HERE / "judge_check.json", "w"), ensure_ascii=False, indent=1)
    print(Counter((o["label"], "flagged" if o["flagged"] else "passed") for o in out))

main()
