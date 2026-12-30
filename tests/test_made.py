import json

from app.made import export_made, made


def _log(agent, did, why=""):
    return {"agent": agent, "did": did, "why": why}


def _state():
    story = lambda n, status, **more: {"title": n, "url": f"https://x.com/{n}", "source": "Dev.to", "status": status, **more}
    fact = {"kind": "fact", "text": "The tool costs five dollars a month.", "quote": "You can run this tool for about five dollars a month."}
    return {"date": "2027-01-01", "team": {
        "stories": [story("Good", "approved", sentences=[fact]), story("Spare", "approved"), story("Weak", "rejected"), story("Fake", "rejected"), story("Extra", "accepted")],
        "log": [
            *(_log("Checker", f"accepted '{n}'", "fine") for n in ("Good", "Spare", "Weak", "Extra")), _log("Checker", "rejected 'Fake'", "an advert"),
            _log("Boss", "picked 'Good'"), _log("Boss", "picked 'Weak'"),
            _log("Writer", "wrote 'Good'"), _log("Checker", "corrected 'It costs 5'", "It costs about 5"), _log("Checker", "approved 'Good'"),
            _log("Writer", "wrote 'Weak'"), _log("Checker", "objected to 'Weak'", "no reason"),
            _log("Boss", "rejected 'Weak'", "its text could not be proven: no reason"), _log("Boss", "replaced it with 'Spare'"),
            _log("Writer", "wrote 'Spare'"), _log("Checker", "approved 'Spare'"),
        ]}}


RUN = {"counts": {"raw_signals": 60, "after_dedup": 50}, "models_used": {"a": 9, "b": 5}, "durations_seconds": {"boss": 2.4, "writer": 3.2}}
BRIEFS = [{"source_url": "https://x.com/Good"}, {"source_url": "https://x.com/Spare"}]


def test_every_story_keeps_its_own_path():
    page = made(_state(), RUN, BRIEFS)
    by = {s["title"]: s for s in page["stories"]}
    assert (page["found"], page["fresh"], page["answers"], page["ai_seconds"]) == (60, 50, 14, 6)
    assert [t for t, s in by.items() if s["published"]] == ["Good", "Spare"]
    assert by["Good"]["first"] and by["Good"]["picked"] and not by["Weak"]["first"]
    assert by["Spare"]["spare"] and not by["Spare"]["picked"]
    assert not by["Fake"]["accepted"] and by["Extra"]["accepted"]
    assert {"who": "Checker", "did": "Corrected it", "why": "", "changes": [["It costs 5", "It costs about 5"]]} in by["Good"]["notes"]
    assert {"who": "Boss", "did": "Dropped it", "why": "no reason", "changes": []} in by["Weak"]["notes"]
    assert by["Good"]["text"][0]["text"].startswith("The tool costs") and by["Weak"]["text"] == []
    assert page["proof"]["quote"].startswith("You can run this tool")


def test_objections_become_plain_words_and_removed_sentences():
    state = _state()
    lost = 'The quote for "It says "hi" to all" is not in the article: "Hello"'
    state["team"]["log"] = [
        _log("Checker", "accepted 'Good'"), _log("Writer", "wrote 'Good'", lost),
        _log("Checker", "objected to 'Good'", f'There is no supported reason to read it; {lost}; The article does not support: "Buy it now."'),
        _log("Checker", "approved 'Good'", "5 sentences, each with its quote"),
    ]
    _, wrote, objected, approved = next(s for s in made(state, RUN, BRIEFS)["stories"] if s["title"] == "Good")["notes"]
    assert (wrote["why"], wrote["changes"]) == ("", [['It says "hi" to all', None]])
    assert (objected["why"], objected["changes"]) == ("The “why it matters” line has no proof.", [["Buy it now.", None]])
    assert approved["why"] == ""


def test_an_edition_the_old_pipeline_finished_is_left_out():
    assert made(_state(), RUN, [*BRIEFS, {"source_url": "https://x.com/Weak"}]) == {}
    assert made({"date": "2026-12-25"}, RUN, BRIEFS) == {}


def test_export_lists_the_newest_first_and_survives_a_broken_file(tmp_path):
    (tmp_path / "state").mkdir()
    for date in ("2027-01-01", "2027-01-04"):
        (tmp_path / "state" / f"{date}.json").write_text(json.dumps({**_state(), "date": date}))
        (tmp_path / f"{date}.json").write_text(json.dumps(RUN))
    (tmp_path / "state" / "2027-01-06.json").write_text("{broken")
    (tmp_path / "state" / "2027-01-08.json").write_text(json.dumps({**_state(), "date": "2027-01-08"}))  # never published
    history = tmp_path / "history.json"
    history.write_text(json.dumps([{"date": d, "briefs": BRIEFS} for d in ("2027-01-01", "2027-01-04", "2027-01-06")]))
    assert export_made(tmp_path, history, tmp_path / "out") == ["2027-01-04", "2027-01-01"]
    assert json.loads((tmp_path / "out" / "index.json").read_text()) == ["2027-01-04", "2027-01-01"]
