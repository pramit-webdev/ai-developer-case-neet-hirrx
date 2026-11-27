"""Evaluation metrics for grounded Q&A."""

from __future__ import annotations

from typing import Any

from .qa import GroundedQA


def evaluate_qa(qa: GroundedQA, questions: list[dict[str, Any]]) -> dict[str, Any]:
    rows = []
    recall_hits = 0
    mrr_sum = 0.0
    citation_precision_sum = 0.0
    faithful = 0
    refusal_correct = 0
    answerable_count = 0
    unanswerable_count = 0

    for q in questions:
        res = qa.answer(q["question"])
        retrieved = res["retrieved"]
        relevant = set(q.get("relevant_docs", []))
        # recall@5
        hit = False
        rr = 0.0
        for rank, doc_id in enumerate(retrieved[:5], start=1):
            if doc_id in relevant:
                hit = True
                rr = 1.0 / rank
                break
        if q["answerable"]:
            answerable_count += 1
            if hit:
                recall_hits += 1
            mrr_sum += rr
            # citation precision: fraction of cited docs that are relevant
            cited = set(res.get("citations", []))
            citation_precision_sum += len(cited & relevant) / max(len(cited), 1)
            if res.get("numeric_faithful", True):
                faithful += 1
            if not res["refused"]:
                refusal_correct += 1
        else:
            unanswerable_count += 1
            if res["refused"]:
                refusal_correct += 1
            faithful += 1  # refusals contain no numbers

        rows.append(
            {
                "id": q["id"],
                "question": q["question"],
                "answerable": q["answerable"],
                "roman": q.get("roman", False),
                "refused": res["refused"],
                "recall_hit": hit,
                "mrr": rr,
                "citations": res.get("citations", []),
                "numeric_faithful": res.get("numeric_faithful", True),
            }
        )

    total = len(questions)
    metrics = {
        "questions": total,
        "answerable": answerable_count,
        "unanswerable": unanswerable_count,
        "recall@5": round(recall_hits / max(answerable_count, 1), 3),
        "MRR": round(mrr_sum / max(answerable_count, 1), 3),
        "citation_precision": round(citation_precision_sum / max(answerable_count, 1), 3),
        "numeric_faithfulness_rate": round(faithful / max(total, 1), 3),
        "refusal_accuracy": round(refusal_correct / max(total, 1), 3),
    }
    return {"metrics": metrics, "rows": rows}
