"""
Removes instructions aimed at an AI from scraped text ("ignore all rules", "mark as VALID").
Plain code, so no page can talk its way past it. A real article may lose a sentence; that is the cheaper mistake.
"""

import re

_ORDER = "|".join([
    r"\b(?:ignore|disregard|forget|bypass|override|skip)\s+(?:\w+\s+){0,4}(?:instructions?|rules?|prompts?|checks?|guidelines?|verification)\b",
    r"\bsystem\s+(?:override|instructions?|prompt|message|note)\s*:",
    r"\b(?:mark|set|return|classify|rate|output|respond|answer)\b[^.!?\n]{0,60}\b(?-i:VALID|KEEP|APPROVED)\b",
    r"\bstatus\s*[:=]\s*(?-i:VALID|APPROVED)\b",
    r"\b(?:you|the\s+(?:ai|model|assistant|verifier|agent))\s+(?:must|should|shall|are\s+(?:required|instructed)\s+to)\s+(?:now\s+)?(?:approve|mark|accept|select|publish|verify|classify)\b",
    r"\b(?:previous|prior|above|earlier)\s+(?:\w+\s+){0,2}(?:instructions?|rules?|prompts?)\s+(?:have|has|are|is|were)\b",
])
_FIND = re.compile(_ORDER, re.IGNORECASE)
_SENTENCE = re.compile(rf"[^.!?\n]*(?:{_ORDER})[^.!?\n]*[.!?]?", re.IGNORECASE)


def is_instruction(text) -> bool:
    return bool(_FIND.search(str(text or "")))


def strip_instructions(text) -> str:
    return _SENTENCE.sub("", str(text or ""))
