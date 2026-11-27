"""Numeric faithfulness guard for grounded answers."""

from __future__ import annotations

import re
from typing import Iterable

# Matches integers, decimals, and INR-style grouped numbers.
NUMBER_RE = re.compile(r"(?<![\w.])(?:INR\s*)?(\d{1,3}(?:,\d{2,3})*(?:\.\d+)?|\d+(?:\.\d+)?)(?![\w])", re.IGNORECASE)


def normalize_number(raw: str) -> str:
    return raw.replace(",", "").replace("INR", "").strip().lower()


def extract_numbers(text: str) -> set[str]:
    found: set[str] = set()
    for m in NUMBER_RE.finditer(text):
        found.add(normalize_number(m.group(1)))
    return found


def numeric_guard(answer: str, cited_texts: Iterable[str]) -> bool:
    """Return True if every number in answer appears in at least one cited chunk."""
    answer_nums = extract_numbers(answer)
    if not answer_nums:
        return True
    cited_nums: set[str] = set()
    for text in cited_texts:
        cited_nums |= extract_numbers(text)
    return answer_nums.issubset(cited_nums)


def block_or_rewrite(answer: str, cited_texts: Iterable[str]) -> str:
    if numeric_guard(answer, cited_texts):
        return answer
    # Rewrite: strip sentences that introduce unsupported numbers is complex;
    # for the prototype we replace the whole answer with a safe refusal.
    return "I could not verify all figures against the cited sources, so I will not state a number. Please check the cited document."
