"""
Tracks runtime pipeline metrics, model calls, node timings, and failure states.
Kept simple and minimal for gate checks, snapshot recording, and evals.
"""

import time
from typing import Dict, Any, List

class RunHealth:
    def __init__(self):
        self.reset()

    def reset(self):
        self.fallbacks: List[Dict[str, str]] = []  # Hard failures
        self.warnings: List[str] = []               # Soft issues (e.g. dropped items)
        self.counts: Dict[str, int] = {}            # Stage counts
        self.content_sources: Dict[str, str] = {}   # Tracked content source kinds
        self.models_used: Dict[str, int] = {}       # Model names and call counts
        self.tokens: Dict[str, Dict[str, int]] = {} # Tokens read and written per model
        self.durations: Dict[str, float] = {}       # Seconds elapsed per node
        self.started = time.time()
        self.llm_calls_count = 0
        self.llm_errors_count = 0
        self._timers: Dict[str, float] = {}

    def set_content_source(self, url: str, source_kind: str):
        """Record content source type (readme, web_page, description_only, empty) for an evidence URL."""
        if url:
            self.content_sources[str(url)] = str(source_kind)

    def mark_fallback(self, node: str, reason: str):
        """Record a hard node failure that blocks publication."""
        self.fallbacks.append({"node": node, "reason": str(reason)})

    @property
    def has_fallbacks(self) -> bool:
        return len(self.fallbacks) > 0

    def add_warning(self, text: str):
        """Record a non-fatal soft issue."""
        self.warnings.append(str(text))

    def record_llm_call(self, node: str, response: Any = None, error: Any = None):
        """Track LLM invocation count, model name, and error status."""
        self.llm_calls_count += 1
        if error is not None:
            self.llm_errors_count += 1
            return
        model = "live-model"
        if response is not None:
            meta = getattr(response, "response_metadata", {}) or {}
            model = meta.get("model_name") or meta.get("model") or getattr(response, "model_name", None) or "live-model"
        self.models_used[str(model)] = self.models_used.get(str(model), 0) + 1
        usage = (getattr(response, "response_metadata", None) or {}).get("token_usage")
        if isinstance(usage, dict):
            used = self.tokens.setdefault(str(model), {"read": 0, "written": 0})
            used["read"] += usage.get("prompt_tokens") or 0
            used["written"] += usage.get("completion_tokens") or 0

    def used(self) -> Dict[str, Any]:
        """What this run has cost so far."""
        return {"llm_calls": self.llm_calls_count, "tokens": self.tokens, "seconds": round(time.time() - self.started)}

    def set_count(self, stage: str, n: int):
        self.counts[stage] = int(n)

    def start_timer(self, node: str):
        self._timers[node] = time.time()

    def stop_timer(self, node: str):
        start = self._timers.pop(node, None)
        if start is not None:
            self.durations[node] = round(self.durations.get(node, 0.0) + (time.time() - start), 2)

health = RunHealth()
