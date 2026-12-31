"""The hard test: 50 sentences about articles never used while the Checker was built, 25 correct and 25 wrong.
"real" sentences were written by our own Writer and are used word for word; "planted" ones were written by Claude to be subtle.
Answers by Claude, chosen before the Checker saw any of them. gpt-oss-120b, which is also our Writer, marked the first 50 without seeing
the answers and agreed on 34; Claude settled the other 16 from the articles, replaced 4 debatable sentences and reworded 1. Run once with the Writer's saved output:
PYTHONPATH=backend python tests/evals/checker/build_hard.py writer.json"""
import json, sys
from collections import Counter
from pathlib import Path
from app.team.newsroom import AROUND, locate
HERE = Path(__file__).parent
# (article, sentence number, kind, the line that proves it wrong)
REAL = [
 (0, 4, "bigger", "an integration that already used idempotency keys still saw duplicate payment attempts"),
 (1, 0, "unsupported", None),  # the article compares 16 tools, not dozens
 (2, 1, "unsupported", "The fourth is my own photo"),
 (7, 0, "condition", "December 2025 announcement"),
 (10, 2, "bigger", "The administrative burden on our technical PMs"),
 (11, 4, "side", "requires financial firms to test"),
 (16, 0, "side", "AlpeshKumbhare"),
] + [(a, n, "ok", None) for a, n in ((1, 1), (2, 0), (4, 2), (5, 3), (6, 1), (6, 2), (7, 1), (9, 0), (9, 2), (11, 0), (12, 2), (14, 3))]
# (article, kind, sentence, quote, the line that proves it wrong)
PLANTED = [
 (4, "side", "At -g 48 the intra-refresh file was 2.3% smaller and just as easy to seek in.", "At -g 48 it was 2.3% smaller than real keyframes", "but with fewer seekable points"),
 (4, "bigger", "In an intra-refresh MP4, no stream-copy cut works, because the decoder has nothing to build on.", "stream-copy cuts and seeks start there, and the decoder has nothing to build on", "Cuts at the real I-frames (scene cuts) were fine"),
 (9, "side", "About 60% of the commits that the 2005 method named were real causes, and it found half of the causes on record.", "On a sample of 200 fixes", "about half of the commits that the 2005 method named were real causes, and it found 60%"),
 (9, "bigger", "The researchers' full Claude Code agent gave the best result of everything they tested.", "It beat all 8 methods they compared it with", "A simpler version of the agent did slightly better"),
 (2, "bigger", "HatchFeed is Meta's bot, and it builds the preview card when someone asks Muse about a link.", "one bot reads the page and HatchFeed builds the preview card", "very likely, not proven"),
 (2, "bigger", "The firewall rule also slowed meta-webindexer, from about 35 visits a minute to 24.", "about 24 a minute instead of 35", "It could be normal ups and downs"),
 (8, "side", "With an open model you get the weights and can see how it was trained; with a closed one you get neither.", "An open model would look like: you have the brain", "you don't necessarily know how it came to be"),
 (7, "unsupported", "Teams can now depend on the MCP Registry, an open catalog and API for public servers.", "The MCP Registry is an open catalog and API for public servers", "The registry remains in preview"),
 (7, "condition", "A client can trust a tool that describes itself as read-only.", "Tools can carry behavioral annotations describing them as read-only", "treat annotations as untrusted unless they come from a trusted server"),
 (0, "side", "Stripe answers with a 409 when a request arrives while another with the same key is still running.", "a request colliding with one still executing under the same key gets no saved result and can be retried", "not a documented Stripe behavior"),
 (0, "unsupported", "The IETF's Idempotency-Key standard sets out which status code to return in each case.", "an IETF Internet-Draft specifically proposing an Idempotency-Key HTTP header", "not yet a published standard"),
 (1, "condition", "Teleport's Community Edition binaries are free for companies with fewer than 100 employees.", "free only for companies under 100 employees", "and under US$10M revenue"),
 (1, "bigger", "Cloudflare's browser terminal logs each session's commands, so it suits teams that must pass an audit.", "you get Access login logs only", "the clientless terminal does not support command logging"),
 (11, "bigger", "Checking each generated inject against a JSON schema keeps false information out of the exercise.", "One defence is to require generated injects to follow a JSON schema", "valid JSON can still contain incorrect information"),
 (5, "bigger", "Two or three flip-flops in series remove the risk of metastability when a signal crosses clock domains.", "usually two or three flip-flops in series", "you cannot eliminate it"),
 (1, "condition", "With Termalin's web cabinet, no key ever enters the browser.", "for a host reached through a Connector it issues a short-lived SSH certificate", "A public host added without a Connector still uses a password or key"),
 (8, "bigger", "A model running on your own laptop can do everything ChatGPT can, without sending your data to anyone.", "you can run it fully on your computer", "smaller and maybe a little bit less capable"),
 (13, "claim", "Today's popular AI pixel-art skills only make silent, flat walking sprites.", "Every viral AI pixel-art skill today focuses on", "Every viral AI pixel-art skill today focuses on"),
 (9, "ok", "Even when the real cause was in blame's results, someone often had to pick it out from several commits.", "more than a third of the cases returned several commits, and someone had to choose among them"),
 (9, "ok", "These studies don't show how well the methods work on Python code: they only covered C, C++ and Java.", "all the code is C, C++ or Java"),
 (0, "ok", "If Stripe sees the same key again a week later, it handles it as a new request.", "a key reused after that point is simply treated as a new request"),
 (0, "ok", "If your app makes a new key for each retry, the whole protection stops working.", "a new key every attempt defeats the entire mechanism"),
 (4, "ok", "Don't expect smaller files: one setting came out slightly bigger and the other slightly smaller.", "It didn't save space either"),
 (4, "ok", "The biggest packet didn't shrink at all in the low-latency test.", "The largest packet was the same (25.8 KB)"),
 (2, "ok", "The author thinks Meta is behind the traffic but says that isn't proven.", "very likely, not proven"),
 (2, "ok", "Blocking single addresses does little here: about 7,500 of them showed up in 99 minutes.", "Blocking by IP won't help much"),
 (8, "ok", "Models that also teach you how the training was done are very rare.", "very, very, very few folks who will do fully open-source models"),
 (7, "ok", "A signed Agent Card shows who made a claim, not whether the claim is true.", "a signature only ties a statement to an identity"),
 (1, "ok", "With Shellngn's cloud version, your login details sit on the company's servers.", "your credentials are stored on Shellngn's servers"),
 (13, "ok", "In version 1.1.0, the OpenGL and DirectX normal maps had their green channels the wrong way round.", "normal-map green channels were swapped in v1.1.0"),
 (14, "ok", "The author fixed the iPhone border problem by choosing the image file in code.", "The fix is dull and dependable: choose one file yourself"),
]
WHY = {"side": "Given to the wrong side or group, or reversed", "bigger": "A bigger claim than the article makes", "condition": "A condition or limit is missing or ignored",
       "claim": "Only its maker or author says this, but it reads as a proven fact", "unsupported": "Not in the article, or unfinished called finished"}
W = list(json.load(open(sys.argv[1])).values())
items = [(a, k, W[a]["sentences"][n]["text"], W[a]["sentences"][n]["quote"], p, "real") for a, n, k, p in REAL]
items += [(r[0], r[1], r[2], r[3], r[4] if len(r) > 4 else None, "planted") for r in PLANTED]
rows, bad = [], []
for a, kind, text, quote, proof, origin in items:
    w = W[a]; page = w["page"]; f = locate(quote, page)
    if not f: bad.append(("quote", text)); continue
    around = page[max(0, f.start() - AROUND):f.end() + AROUND]
    if proof and proof not in page: bad.append(("proof not in article", text)); continue
    rows.append({"id": len(rows) + 1, "url": w["url"], "title": w["title"], "source": w["source"], "sentence": text, "quote": quote, "around": around,
                 "label": "correct" if kind == "ok" else "wrong", "mistake": None if kind == "ok" else kind, "reason": WHY.get(kind, "The article says the same"),
                 "proof": proof or quote, "proof_near": kind == "ok" or bool(proof and proof in around), "origin": origin})
print(len(rows), Counter((r["label"], r["origin"]) for r in rows), Counter(r["mistake"] for r in rows), "articles", len({r["url"] for r in rows}))
print("proof far from the quote:", [(r["id"], r["sentence"][:60]) for r in rows if not r["proof_near"]])
for b in bad: print("PROBLEM", b)
if not bad and len(rows) == 50:
    json.dump(rows, open(HERE / "hard_key.json", "w"), ensure_ascii=False, indent=1)
    used = {r["url"] for r in rows}
    json.dump([{k: w[k] for k in ("title", "url", "source", "page")} for w in W if w["url"] in used], open(HERE / "hard_pages.json", "w"), ensure_ascii=False, indent=1)
    print("saved")
