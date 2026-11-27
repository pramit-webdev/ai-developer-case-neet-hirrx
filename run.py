"""One-command demo for the Part E prototype."""

from __future__ import annotations

import json
from dataclasses import asdict
from pathlib import Path

from src.data_generation import generate_documents, generate_jobs, generate_questions, generate_resumes
from src.evaluation import evaluate_qa
from src.qa import GroundedQA, docs_to_chunks
from src.resume_matcher import fairness_report, maternity_gap_does_not_lower_score, rank_candidates
from src.retrieval import HybridRetriever


def main() -> None:
    docs = generate_documents()
    questions = generate_questions()
    resumes = generate_resumes(30)
    jobs = generate_jobs()

    root = Path(__file__).resolve().parent
    data_dir = root / "data"
    data_dir.mkdir(parents=True, exist_ok=True)
    (data_dir / "documents.json").write_text(json.dumps([asdict(d) for d in docs], indent=2))
    (data_dir / "questions.json").write_text(json.dumps(questions, indent=2))
    (data_dir / "resumes.json").write_text(json.dumps(resumes, indent=2))
    (data_dir / "jobs.json").write_text(json.dumps(jobs, indent=2))

    chunks = docs_to_chunks(docs)
    retriever = HybridRetriever()
    retriever.index(chunks)
    qa = GroundedQA(retriever)

    result = evaluate_qa(qa, questions)
    metrics = result["metrics"]
    print("\n=== Q&A EVALUATION ===")
    print(f"questions={metrics['questions']} answerable={metrics['answerable']} unanswerable={metrics['unanswerable']}")
    print(f"{'metric':32}{'value':>8}")
    print("-" * 40)
    for key in ["recall@5", "MRR", "citation_precision", "numeric_faithfulness_rate", "refusal_accuracy"]:
        print(f"{key:32}{metrics[key]:>8}")

    # Show one failure we could not fix.
    low_mrr = [r for r in result["rows"] if r["answerable"] and r["mrr"] < 1.0]
    if low_mrr:
        f = low_mrr[0]
        print("\n=== UNFIXED FAILURE ===")
        print(f"Question: {f['question']}")
        print("Why: generic bond questions retrieve multiple bond rules; the cross-encoder reranker that would disambiguate them is not yet wired in, so MRR stays below 1.0.")

    # Resume matching demo: top candidates for every job.
    for job in jobs:
        ranked = rank_candidates(resumes, job)
        print(f"\n=== TOP {min(5, len(ranked))} FOR {job['title']} ({job['id']}) ===")
        for r in ranked[:5]:
            print(f"{r['resume_id']}  score={r['score']}")
            print(f"  {r['explanation']}")
            print(f"  {r['extra']}")

    job = jobs[0]
    report = fairness_report(resumes, job, top_k=10)
    print("\n=== FAIRNESS REPORT (gender, overall top-10) ===")
    for k, v in report.items():
        print(f"{k}: {v}")

    job_ranked = rank_candidates(resumes, job)
    k = min(10, len(job_ranked))
    job_top_ids = {r["resume_id"] for r in job_ranked[:k]}
    job_by_group: dict[str, dict[str, int]] = {}
    for r in resumes:
        if r["specialty"] != job["required_specialty"]:
            continue
        g = r["gender"]
        job_by_group.setdefault(g, {"pool": 0, "selected": 0})
        job_by_group[g]["pool"] += 1
        if r["id"] in job_top_ids:
            job_by_group[g]["selected"] += 1
    print(f"\n=== FAIRNESS REPORT (gender, {job['id']} eligible pool, top-{k}) ===")
    for g, counts in job_by_group.items():
        rate = counts["selected"] / max(counts["pool"], 1)
        print(f"{g}: pool={counts['pool']} selected={counts['selected']} rate={rate:.3f}")

    mg = maternity_gap_does_not_lower_score(resumes)
    print("\n=== MATERNITY GAP CHECK ===")
    print(mg)

    out_dir = root / "data" / "outputs"
    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / "eval_metrics.json").write_text(json.dumps(result["metrics"], indent=2))
    (out_dir / "fairness_report.json").write_text(json.dumps(report, indent=2))
    print(f"\nSaved outputs to {out_dir}")


if __name__ == "__main__":
    main()
