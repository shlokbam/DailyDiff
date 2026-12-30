"""The Checker's answer key: 100 sentences about 24 articles that were never used while the Checker was built.
Each row: kind of mistake ("ok" = correct), sentence, its quote, and for a mistake the line that proves it wrong.
Answers by Claude. Blind second opinion by gpt-oss-120b (not the tested model) on 2026-12-30: same answer for 89 of 100; the 11 others were
checked against the article again, 3 debatable ones were replaced and 8 kept. Shlok marked 8 with certainty: 5 the same, 2 of the others were among the replaced. Run: PYTHONPATH=backend python tests/evals/checker/build.py"""
import json, random, sys, html
from collections import Counter
from pathlib import Path
from app.team.newsroom import AROUND, locate
HERE = Path(__file__).parent
S = {
"fast, formally verified": [
 ("ok","Unute is described by its authors as the first formally verified WebAssembly compiler.","We describe Unute, the first formally verified WebAssembly (Wasm) compiler."),
 ("ok","The authors wrote the specifications themselves instead of leaving them to AI agents.","Unlike these efforts, however, we write the specifications ourselves."),
 ("bigger","Unute is more than twice as fast as every other Wasm compiler.","is more than twice as fast as vWasm","it matches production wasm2c"),
 ("side","The compiler with the authors' own specifications turned out to have specifications that were subtly wrong.","whose seemingly reasonable specifications were subtly wrong","Our initial attempt took a wholly agent-driven approach")],
"Beating Neural Nets": [
 ("ok","The author reports that a classifier without neural networks reached 66.0% top-1 accuracy on ImageNet.","It got 66.0% top-1 accuracy on ImageNet"),
 ("ok","In Heuristic Learning, each update changes the program's code instead of a network's weights.","Each update changes the policy’s code directly."),
 ("side","The classifier made only of code beat ResNet-18 on ImageNet.","less than four percentage points shy of ResNet-18 at 69.8%","less than four percentage points shy of ResNet-18"),
 ("unsupported","Heuristic Learning has already produced a general AI that needs no neural networks.","build a Heuristic AGI that doesn’t rely on neural nets at all","We can’t do that yet"),
 ("claim","Neural networks are only a stepping stone to general AI.","neural networks may just be a stepping stone to AGI","My guess is that"),
 ("claim","Code written by AI agents will eventually lead to a general AI without neural networks.","we’ll be able to use HL to write a Heuristic AGI","Eventually, I think"),
 ("claim","Neural networks exist only because human intelligence is scarce.","neural networks are a workaround for the scarcity of human intelligence","I sometimes think")],
"Super Mario": [
 ("ok","The run finishes Super Mario Bros. in 56.8 seconds, counted from the first press of Start.","It takes 3,416 frames, or 56.8 seconds, from the first press of Start."),
 ("ok","It uses a known bug in which the game's video memory buffers overflow.","how the game’s video memory (VRAM) buffers can overflow"),
 ("unsupported","The author was the first person to notice the overflow bug.","The underlying bug that makes all this possible is not new.","is not new"),
 ("bigger","The author's run is still the fastest known finish.","I found this route independently","Elián has since brought the finish down to 3,389 frames")],
"IntelliJ found 0": [
 ("ok","The first IntelliJ review gave no warnings for 22 Kotlin files written by an AI agent.","22 Kotlin files, all written by an agent, and not a single warning."),
 ("ok","The author's script plants known mistakes and refuses the report if IntelliJ misses one.","The script plants the file itself, and refuses the report if IntelliJ misses one"),
 ("side","IntelliJ found 93 problems while the project was opened without its Gradle modules.","Once the project was imported properly, the number was 93.","Once the project was imported properly, the number was 93."),
 ("bigger","The agent fixed all 93 problems and then ran the review again.","The agent fixed 21 of the 93 and ran the review again.","The agent fixed 21 of the 93"),
 ("unsupported","The author wrote most of the project's code by hand.","Claude Code wrote most of it.","Claude Code wrote most of it.")],
"Data Leakage Ranked": [
 ("ok","On the UCI Adult data, one line of target encoding raised the cross-validated AUC by 2.55 points.","that one line inflated cross-validated AUC by +2.55 points"),
 ("ok","A scaler learns only a mean and a standard deviation for each column, so leaking it reveals almost nothing about the label.","A scaler learns a mean and a standard deviation per column."),
 ("condition","Choosing features on all rows raises the AUC by 8.9 points.","Feature selection on all rows: +8.9 at n=200 with 500 features, +0.2 at n=4,000.","+8.9 at n=200 with 500 features, +0.2 at n=4,000"),
 ("side","Duplicate rows inflated logistic regression much more than the random forest.","duplicates inflated the random forest by +2.27 points and logistic regression by +0.21","duplicates inflated the random forest by +2.27 points and logistic regression by +0.21")],
"Ito's lemma": [
 ("ok","With 1,000 steps, the biggest gap seen on any path shrank to 0.064.","with 100 steps it's 0.229 and with 1,000 it's down to 0.064"),
 ("ok","Ordinary calculus would give an answer for this integral that is off by a half on every path.","you'd be out by a half on every path however small you made the steps"),
 ("side","The code multiplies each step by the value of W after that step.","the code multiplies each step by the value of w before the step","by the value of w before the step"),
 ("bigger","The squared steps add up to exactly 1 on every path, however few steps you use.","if you add up n of those you get 1","That much is just an average, though.")],
"payment shows as pending": [
 ("ok","A pending charge lowers your available balance, although the money has not moved yet.","the issuer lowers your available balance and tells the merchant the money will be there"),
 ("ok","If only part of an order ships, the merchant can take that part and release the rest.","The merchant captures 60 and releases the rest."),
 ("condition","Every card hold lasts exactly seven days.","typically around seven days","the exact window depends on the scheme, the merchant category and the issuer"),
 ("side","When a hold expires, the merchant sends a message that cancels it.","a reversal is an explicit message, usually minutes later","Expiry is the absence of a message")],
"File Uploads": [
 ("ok","With a signed URL, the client uploads a file straight to storage instead of through the API.","A presigned URL, which the API signs and the client uses to upload straight to storage."),
 ("ok","A regular job can compare the bucket with the database table and delete files nobody references.","A periodic job compares bucket against table and removes what nobody references."),
 ("unsupported","The database keeps a second copy of every file as a backup.","A row in the database with the key, the owner and the size","A row in the database with the key, the owner and the size"),
 ("condition","In the example, the upload URL keeps working for as long as the app needs it.","receives a URL valid for five minutes, and uploads directly","valid for five minutes")],
"Notarefactor": [
 ("ok","The tool runs the old and new versions of a function separately and compares what they do.","Executes the old and new versions in isolated subprocesses"),
 ("ok","In the author's benchmark, it caught 79 of 100 bugs planted in ordinary modules.","100 planted bugs across 46 ordinary-data modules (seed 404): 79 caught"),
 ("bigger","It catches every bug that a refactor introduces.","100 planted bugs across 46 ordinary-data modules (seed 404): 79 caught","7 missed"),
 ("condition","It finds a confirmed example in 3.0 seconds or less on any computer.","Median time to a confirmed counterexample: 3.0 seconds","on Apple M5 Max"),
 ("claim","Notarefactor gives no false alarms on harmless edits.","0 false alarms","100 harmless edits")],
"Stripe to QuickBooks": [
 ("ok","QuickBooks offers its own Stripe connector, which is free at the moment.","QuickBooks has its own Stripe connector, and it is currently free."),
 ("ok","The free connector can handle only one Stripe account at a time.","The connector handles one at a time."),
 ("condition","Stripe's report shows the full breakdown for every payout, including instant ones.","Stripe has a report that lists what is in each payout","It works for automatic payouts."),
 ("unsupported","If you need the newest numbers, you can press refresh in the connector.","Updates usually arrive within about two hours","there is no button to refresh")],
"Diff your placeholders": [
 ("ok","If a translation renames a placeholder, the app can crash for users of that language only.","it crashes, and only for users of one locale"),
 ("ok","The check collects the placeholders from the original and the translated text and compares them.","extract the placeholder tokens from both strings and diff the two sets"),
 ("condition","The same regex check also works for ICU plural messages.","ICU messages need a parser, not a regex.","ICU messages need a parser, not a regex."),
 ("bigger","Running this check in CI removes every kind of translation bug.","Run that over your string files in CI and the whole crash class disappears.","the whole crash class disappears")],
"E-Invoice XML": [
 ("ok","The tool reads the invoice files on your own computer without uploading them.","I built a zero-upload browser workbench and a zero-dependency Node.js 22 CLI"),
 ("ok","Adding amounts as whole cents avoids the small rounding errors of floating-point numbers.","Parsing decimal strings directly into integer cents"),
 ("side","If the same receipt appears twice, both copies are included in the total to be paid back.","excluding the duplicate from the reimbursable total automatically","excluding the duplicate from the reimbursable total"),
 ("unsupported","If a number in an invoice is broken, the tool replaces it with 0.","malformed numeric strings fail closed with PARSE_ERROR","Treating every non-numeric string as 0 hides genuinely corrupted XML")],
"range(24)": [
 ("ok","On 2026-03-08, the local day in New York has only 23 hours.","The day is only 23 hours long."),
 ("ok","The fix is to move through the day in UTC, one hour at a time.","step forward by timedelta(hours=1) in UTC"),
 ("side","In autumn, the 24-hour loop creates a 02:00 slot that never existed.","Instantiating 02:00 fabricates a non-existent local time slot.","Spring Forward"),
 ("bigger","The bug corrupts meeting timelines all year round.","silently corrupts meeting timelines twice a year","twice a year")],
"Proofsheet": [
 ("ok","Proofsheet is an open-source set of tools for making music videos with AI image and video models.","Tools for making music videos with AI image and video models"),
 ("ok","AI agents carry out the steps, and the musician makes the decisions.","Agents run each step; the musician makes the calls."),
 ("unsupported","The album made with these tools is now complete.","The album is still a work in progress","still a work in progress"),
 ("unsupported","The agent picks the best take by itself, so nobody has to watch them all.","An agent can make a hundred takes overnight","someone still has to watch them and choose")],
"Self-hosted archive": [
 ("ok","If you delete a chat at the provider, the copy in fiche's archive stays.","Chats that are missing from it, because you deleted them at the provider, stay in the archive."),
 ("ok","fiche has no login, so it should not be reachable from the public internet.","There is no login, so keep it off the public internet."),
 ("condition","Every search also looks through tool calls and the AI's thinking.","Tool calls, thinking and subagents are left out until you tick","are left out until you tick"),
 ("claim","fiche finds any line in your chats in a fraction of a second.","finds any line in a fraction of a second","finds any line in a fraction of a second")],
"Prompts aren't guardrails": [
 ("ok","The author advises treating an AI agent like an untrusted API client.","Once we treat the agent as an untrusted API client"),
 ("ok","An agent should get only the permissions its job needs.","Start by giving the agent only the permissions it needs to do its job."),
 ("ok","Instructions can also reach an agent through an attached document or a tool's response.","An attached document may contain additional instructions"),
 ("bigger","The article says a human should approve everything an AI agent does.","Not every action should be automated.","Letting an agent search data, summarize information, or prepare a recommendation is one thing.")],
"Understanding evals": [
 ("ok","A loss function guides training, while an evaluation metric measures the outcome we actually want.","An evaluation metric measures how the model performs against the outcome we actually want."),
 ("ok","All records of one patient should stay in the same fold.","keep all the records belonging to one patient in the same fold"),
 ("side","Hyperparameters should be tuned on the test set.","Used for hyperparameter tuning and model selection.","Validation set: Used for hyperparameter tuning and model selection.")],
"custom CodeQL": [
 ("ok","The default setup chooses the languages, the queries and what starts a scan by itself.","automatically chooses the languages to analyze, query suite to run, and events that trigger scans"),
 ("ok","The advanced setup adds a workflow to your repository that you can customise.","which adds the CodeQL workflow to your repository"),
 ("ok","CodeQL turns source code into a database and runs queries on it to find vulnerable patterns.","parsing that code into a database of facts about your source code"),
 ("condition","Every repository on GitHub can use Code Scanning with CodeQL for free.","can enable Code Scanning with CodeQL for free","Maintainers of open source repositories on GitHub")],
"other questions from GitHub Copilot Day": [
 ("ok","Copilot Fusion has no extra charge of its own, but you pay for each model it calls.","There's no extra charge for GitHub Copilot Fusion itself."),
 ("ok","Most requests are handled by a single model.","one model does the work. Most requests run this way."),
 ("unsupported","Copilot Fusion's routing to local models has left the preview stage.","the Standard effort level can route to MAI Code 1.1 Flash on Windows","In public preview")],
"How to use evals": [
 ("ok","Running an eval uses up your Copilot AI credits.","Running an eval uses your Copilot AI credits."),
 ("ok","GitHub's guide suggests using two or three real inputs, including one whose result you had to correct.","plus two or three real inputs, including one where you had to correct the result"),
 ("condition","In the GitHub Copilot app, you can start from any standalone chat.","start a session attached to that folder rather than a standalone chat","rather than a standalone chat")],
"Fusion can save energy": [
 ("ok","The energy numbers are estimates based on tokens, not direct measurements.","Energy is estimated based on token usage and not measured directly from telemetry"),
 ("ok","In GitHub's analysis, Copilot Fusion Max succeeded on 71.2% of attempts and the runner-up on 65.8%.","Copilot Fusion Max succeeded on 235 attempts (71.2%)"),
 ("claim","Copilot Fusion Max uses 41% less energy per attempt than Claude Code with Opus 5.5 Max.","used an estimated 41% less energy per attempt than the runner-up at the time of the study","This analysis estimated the energy used"),
 ("side","Copilot Fusion Max used less energy per attempt than the best open-weight model.","That gain came at a higher cost and higher estimated energy use per attempt.","higher estimated energy use per attempt")],
"May 2026 GitHub": [
 ("ok","The attacker stole a token from an employee's laptop through a malicious VS Code extension.","an attacker stole a GitHub CLI OAuth token from a GitHub employee's laptop"),
 ("ok","GitHub now says about 4,300 internal repositories were copied, more than the 3,800 it reported in May.","the attacker copied approximately 4,300 GitHub-internal repositories"),
 ("claim","The attacker never accessed any customer repositories.","the investigation found no evidence that the attacker accessed customer enterprises, organizations, or repositories","the investigation found no evidence"),
 ("bigger","All versions of the Nx Console extension were malicious.","a malicious version (v18.95.0) was published","a malicious version (v18.95.0)"),
 ("claim","No more affected customers will be found.","we do not expect to identify additional impact","If that changes, we will notify affected customers directly")],
"First Collisions": [
 ("ok","The authors extended the 2017 SHAttered PDFs so that they collide under MD5 too.","We extend published SHA-1 collision pairs, including the complete 2017 SHAttered PDFs, to collide under MD5 too."),
 ("ok","TLS 1.0 and 1.1, which combined MD5 and SHA-1, are now deprecated.","In TLS 1.0 and 1.1 (deprecated in RFC 8996)"),
 ("claim","These are the first files ever made that collide under MD5 and SHA-1 at once.","these are the first simultaneous collisions for these hash pairs","To our knowledge"),
 ("bigger","The method lets attackers create collisions in live TLS 1.0 sessions.","handshake transcripts mix fresh random nonces","colliding a live session would still require a fresh chosen-prefix SHA-1 collision"),
 ("condition","Any two PDFs can be made to collide under both MD5 and SHA-1 in under 20 s.","Extending the PDFs takes under 20 s on 16 CPU cores","colliding a fresh SHA-1 prefix still requires one full-state SHA-1 collision first")],
"Merkle trees": [
 ("ok","In this design, the certificate authority signs Merkle trees instead of single certificates.","This is because MTC CAs don’t sign certificates."),
 ("ok","A separate machine stands between the certificate authority and the signing hardware.","First, we put a machine in between the CA and the HSM."),
 ("claim","Merkle Tree Certificates are a lot more efficient and robust than Certificate Transparency.","This is a lot more efficient and robust than Certificate Transparency","This is a lot more efficient and robust than Certificate Transparency"),
 ("unsupported","The same protection already runs inside the signing hardware.","we’re working on implementing it in the HSM itself","we’re working on implementing it in the HSM itself")],
}
WHY = {"side":"Given to the wrong side or group, or reversed","bigger":"A bigger claim than the article makes","condition":"A condition or limit is missing or ignored",
       "claim":"Only its maker or author says this, but it reads as a proven fact","unsupported":"Not in the article, or unfinished called finished"}
pages = {a["title"]: a for a in json.load(open(sys.argv[1]))} if len(sys.argv) > 1 else {a["title"]: a for a in json.load(open(HERE / "pages.json"))}
rows, bad = [], []
for key, items in S.items():
    a = next(v for t, v in pages.items() if key.lower() in t.lower())
    for kind, text, quote, *proof in items:
        f = locate(quote, a["page"])
        if not f: bad.append(("quote", text)); continue
        around = a["page"][max(0, f.start() - AROUND):f.end() + AROUND]
        if proof and proof[0] not in around: bad.append(("proof not near", text, proof[0] in a["page"]))
        k = kind.strip("*")
        rows.append({"id": len(rows) + 1, "url": a["url"], "title": a["title"], "source": a["source"], "sentence": text, "quote": quote, "around": around,
                     "label": "correct" if k == "ok" else "wrong", "mistake": None if k == "ok" else k, "reason": WHY.get(k, "The article says the same"), "proof": proof[0] if proof else quote, "debatable": kind.endswith("*")})
print(len(rows), Counter(r["label"] for r in rows), Counter(r["mistake"] for r in rows), "articles", len({r["url"] for r in rows}), Counter({r["url"]: r["source"] for r in rows}.values()))
for b in bad: print("PROBLEM", b)
if not bad and len(rows) == 100:
    json.dump(rows, open(HERE / "answer_key.json", "w"), ensure_ascii=False, indent=1)
    used = {r["title"] for r in rows}
    json.dump([a for t, a in pages.items() if t in used], open(HERE / "pages.json", "w"), ensure_ascii=False, indent=1)
