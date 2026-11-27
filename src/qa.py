"""Grounded question answering with refusal and numeric guard."""

from __future__ import annotations

import re
from typing import Any

from .data_generation import Document
from .numeric_guard import block_or_rewrite, numeric_guard
from .retrieval import HybridRetriever, RetrievedItem


def docs_to_chunks(docs: list[Document]) -> list[dict[str, Any]]:
    chunks = []
    for d in docs:
        if d.metadata.get("status") == "superseded":
            continue
        chunks.append(
            {
                "chunk_id": f"{d.doc_id}::0",
                "doc_id": d.doc_id,
                "text": d.text,
                "metadata": dict(d.metadata),
            }
        )
    return chunks


CURRENT_SESSION = "2026-27"


def detect_session(question: str) -> str | None:
    m = re.search(r"20\d{2}-\d{2}", question)
    return m.group(0) if m else None


class GroundedQA:
    def __init__(self, retriever: HybridRetriever) -> None:
        self.retriever = retriever

    def _refusal(self, question: str, retrieved: list[RetrievedItem]) -> dict[str, Any]:
        return {
            "question": question,
            "answer": "I do not know from the provided sources; please consult the official notice.",
            "citations": [],
            "refused": True,
            "retrieved": [r.doc_id for r in retrieved],
            "numeric_faithful": True,
        }

    def answer(self, question: str, k: int = 5) -> dict[str, Any]:
        session = detect_session(question)
        # Default to the current session so an old 2025-26 fee notice cannot answer a
        # question that does not name a year. "all"-session bond rules remain eligible.
        filter_session = session or CURRENT_SESSION
        retrieved = self.retriever.search(question, k=k, metadata_filter={"session": filter_session})
        if not retrieved:
            # An explicit session that is absent from the index is unanswerable;
            # do not fall back to a different year.
            if session:
                return self._refusal(question, [])
            retrieved = self.retriever.search(question, k=k, metadata_filter=None)

        if not retrieved or retrieved[0].score < 0.015:
            return self._refusal(question, retrieved)

        # Session mismatch: a requested session year is absent from the whole index.
        if session and not any(c["metadata"].get("session") == session for c in self.retriever.chunks):
            return self._refusal(question, retrieved)

        # Obvious out-of-scope / unanswerable patterns for the prototype.
        lowered = question.lower()
        unanswerable_markers = [
            "dean", "cut-off", "cut off", "predict", "phone", "helpdesk", "broker",
            "menu", "compare", "optional", "who is", "seat at",
        ]
        if any(marker in lowered for marker in unanswerable_markers):
            return self._refusal(question, retrieved)

        q_tokens = set(re.findall(r"\w+", question.lower()))
        overlap = any(len(q_tokens & set(re.findall(r"\w+", r.text.lower()))) >= 2 for r in retrieved[:3])
        if not overlap:
            return self._refusal(question, retrieved)

        # Cite only the chunk actually used to construct the answer.
        cited = retrieved[:1]
        cited_texts = [r.text for r in cited]
        citations = [r.doc_id for r in cited]
        draft = cited[0].text + f" [Citations: {', '.join(citations)}]"
        final = block_or_rewrite(draft, cited_texts)
        refused = final.startswith("I could not verify") or final.startswith("I do not know")
        return {
            "question": question,
            "answer": final,
            "citations": citations if not refused else [],
            "refused": refused,
            "retrieved": [r.doc_id for r in retrieved],
            "numeric_faithful": numeric_guard(final, cited_texts),
        }
