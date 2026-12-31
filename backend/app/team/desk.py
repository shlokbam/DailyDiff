"""
Every AI call the team makes goes through one Desk. It counts calls, paces each model,
waits out short rate limits and moves to the next model when one fails.
"""

import json
import logging
import os
import re
import time
from collections import defaultdict, deque
from typing import Any, Callable, Dict, List

from app.agents.models import get_models
from app.config import FALLBACK_MODEL_MISTRAL, GROQ_FALLBACK_MODELS
from app.run_health import health

logger = logging.getLogger("DailyDiff.team")

MAX_CALLS = 19  # per run, after the Skeptic's one
TOKENS_PER_MINUTE = 7000  # the limit is 8,000 per model; our estimates are rough
ANSWER_TOKENS = 1200
REQUESTS_PER_MINUTE = {FALLBACK_MODEL_MISTRAL: 2}  # Mistral's free plan; Groq's limit is never reached
CHECK_ANSWER = 2500  # its question is long, and the two count together
LONG_ANSWER = 4000  # the default cut long answers off; with our longest question this stays under the limit
WINDOW = 62
MAX_SECONDS = 600  # the GitHub job stops at 20 minutes, and the old pipeline may still need its turn after a crash
MAX_WAIT = 60
MAX_TOTAL_WAIT = 120  # for one question to one model; its limit can move while we wait
REST_SECONDS = 180  # how long to leave a model alone after an outage

# A second opinion: the model that reviews the text is not the one that writes it.
# It allows only 1,000 output tokens a minute, so it gets the jobs with short answers,
# and refuses a request that doesn't promise one.
SHORT_ANSWER = 700
SECOND_MODEL = os.getenv("TEAM_SECOND_MODEL", GROQ_FALLBACK_MODELS[0])
PREFERRED = {"reviewer": SECOND_MODEL, "boss": SECOND_MODEL}


class TeamError(Exception):
    """The team can't go on now. The next run continues from the notebook."""


class OutOfCalls(TeamError):
    pass


class NoModel(TeamError):
    pass


class BadAnswer(Exception):
    """The model answered twice, but not in a usable form."""


def _parse(text: str) -> Any:
    text = re.sub(r"<think>.*?</think>", "", text, flags=re.DOTALL).strip()
    text = re.sub(r"^```\w*\s*|\s*```$", "", text)
    return json.loads(text)


def _rate_limit_seconds(error: Exception):
    """Seconds to wait if this is a rate limit, else None."""
    text = str(error)
    if "429" not in text and "rate limit" not in text.lower():
        return None
    match = re.search(r"try again in (?:(\d+)h)?(?:(\d+)m(?!s))?(?:([\d.]+)(ms|s))?", text)
    if not match or not any(match.groups()):
        return MAX_WAIT + 1  # no time given: treat it as long
    hours, minutes, amount, unit = match.groups()
    seconds = float(amount or 0) / (1000 if unit == "ms" else 1)
    return int(hours or 0) * 3600 + int(minutes or 0) * 60 + seconds + 1


class Desk:
    def __init__(self, max_calls: int = MAX_CALLS, sleep: Callable[[float], None] = time.sleep, clock: Callable[[], float] = time.monotonic):
        self.max_calls, self.calls = max_calls, 0
        self._sleep, self._clock = sleep, clock
        self._deadline = clock() + MAX_SECONDS
        self._used: Dict[str, deque] = defaultdict(deque)
        self._resting: Dict[str, float] = {}  # model -> when to try it again
        self.by_role: Dict[str, List[str]] = defaultdict(list)

    @property
    def left(self) -> int:
        return self.max_calls - self.calls

    def _pause_needed(self, model: str, tokens: int) -> float:
        used, now = self._used[model], self._clock()
        while used and now - used[0][0] >= WINDOW:
            used.popleft()
        total, wait = sum(n for _, n in used) + tokens, 0.0
        for at, n in used:
            if total <= TOKENS_PER_MINUTE:
                break
            total -= n
            wait = WINDOW - (now - at)
        most = REQUESTS_PER_MINUTE.get(model)
        if most and len(used) >= most:
            wait = max(wait, WINDOW - (now - used[-most][0]))
        return wait

    def ask(self, role: str, prompt: str, valid: Callable[[Any], bool], temperature: float = 0.0, keep: int = 0) -> Any:
        """The parsed JSON answer, leaving at least `keep` calls for later. Raises BadAnswer, OutOfCalls or NoModel."""
        models = sorted(get_models(temperature), key=lambda m: m[0] != PREFERRED.get(role))  # stable: keeps the chain order
        # Leave out models that are down or out of quota, unless that leaves none
        awake = [m for m in models if self._resting.get(m[0], 0) <= self._clock()]
        models = awake or models
        reason, unusable = "", 0
        for name, llm in models:
            waited, reminded = 0.0, False
            if name == PREFERRED.get(role) == SECOND_MODEL:
                llm = llm.bind(max_tokens=SHORT_ANSWER)
            elif name != SECOND_MODEL:
                llm = llm.bind(max_tokens=CHECK_ANSWER if role == "checker" else LONG_ANSWER)
            text = prompt
            while True:
                tokens = len(text) // 4 + ANSWER_TOKENS
                self._sleep(self._pause_needed(name, tokens))
                if self.left <= keep or self._clock() > self._deadline:
                    raise OutOfCalls(f"Stopped after {self.calls} calls (limit: {self.max_calls} calls, {MAX_SECONDS}s)")
                health.start_timer(role)
                try:
                    answer = llm.invoke(text)
                except Exception as error:
                    health.record_llm_call(role, error=error)
                    seconds = _rate_limit_seconds(error)
                    if seconds is not None and seconds <= MAX_WAIT and waited + seconds <= MAX_TOTAL_WAIT:
                        waited += seconds
                        self._sleep(seconds)
                        continue
                    if "too large" not in str(error):  # that is about this one question, not the model
                        self._resting[name] = self._clock() + (seconds or REST_SECONDS)
                    reason = f"{name}: {str(error)[:400]}"
                    logger.warning(f"{role}: moving on from {reason}")
                    break
                finally:
                    health.stop_timer(role)
                self.calls += 1  # only answers count; failures are limited by resting and by time
                health.record_llm_call(role, response=answer)
                usage = (getattr(answer, "response_metadata", None) or {}).get("token_usage") or {}
                self._used[name].append((self._clock(), usage.get("total_tokens") or tokens))
                self.by_role[role].append(name)
                try:
                    data = _parse(str(answer.content))
                    if valid(data):
                        return data
                    problem = "wrong shape"
                except ValueError as error:
                    problem = str(error)
                logger.warning(f"{role}: {name} gave an unusable answer ({problem}, ended by {(getattr(answer, 'response_metadata', None) or {}).get('finish_reason')}): {str(answer.content)[:300]!r}")
                if reminded:
                    unusable += 1
                    reason = f"{name}: {problem}"
                    if unusable == 2:  # two models failed the same question, so the question is the problem
                        raise BadAnswer(f"{role}: {problem}")
                    break
                reminded = True
                text = f"{prompt}\n\nIMPORTANT: Return ONLY valid JSON in the exact format above, with an entry for every id and no other text."
        if unusable:
            raise BadAnswer(f"{role}: {reason}")
        raise NoModel(f"No model could answer for {role} ({reason})")
