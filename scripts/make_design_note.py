"""Generate the design note PDF."""

from pathlib import Path

from fpdf import FPDF

ROOT = Path(__file__).resolve().parents[1]

pdf = FPDF()
pdf.set_auto_page_break(auto=True, margin=15)
pdf.set_margins(15, 15, 15)
pdf.add_page()
pdf.set_font("Helvetica", "", 9)
pdf.cell(0, 5, "AI Developer case - private LLM platform on one GPU | Pramit", ln=True)
pdf.set_font("Helvetica", "B", 14)
pdf.cell(0, 8, "Executive summary", ln=True)
pdf.set_font("Helvetica", "", 9.5)

exec_summary = [
 "We will build a private, on-premises AI platform on the existing RTX 6000 48 GB workstation for NEET.info Counsellor Assist and Hirrx Match, with no student or doctor data leaving the building. Recommendation: use Model L (32B, 4-bit weights, 8-bit KV cache) as the NEET answerer for 81% quality and citation fidelity, plus Model S (8B) for query routing and Hirrx explanations; store weights and indexes on the NVMe volumes. Memory: Model L leaves about 24 GB for KV cache, enough for roughly 28 concurrent 3,500-token sequences at 16-bit KV (56 at 8-bit); Model XL leaves only 2.7 GB (2-5 sequences), so XL is not viable on one card.",
 "Capacity: result day is the binding constraint. I treat each of the 6 turns in a chat as one model request: 90,000 turns in the worst hour, i.e. 25 requests/s, 80,000 prompt tokens/s and 7,000 output tokens/s, against an estimated 200-300 tokens/s aggregate decode for Model L with continuous batching. Normal days fit on Model L; the season peak needs most simple traffic routed to Model S, and result day still exceeds one card even with queueing. I ask the founder to approve the second GPU if, after caching and an 8B fallback for simple questions, p95 full-answer latency still exceeds 9 s on result day (expected: yes).",
 "Retrieval: hybrid BM25 + multilingual dense embeddings fused with RRF, with an active-status and session-year filter so a 2025-26 fee notice can never answer a 2026-27 question (Incident 1). Bengali/Hindi typed in Roman script is handled by multilingual embeddings plus BM25 on the raw tokens; LLM query rewriting is the fallback for low-confidence queries. A numeric guard blocks any answer containing a number not present verbatim in a cited chunk; citation precision target 0.98, numeric faithfulness 0.995.",
 "Fairness and law: Hirrx ranking separates hard NMC eligibility rules from learned extraction/embedding/reranking, audits selection-rate ratios (target >=0.8) and exposure parity, and treats maternity, illness and caregiving gaps as non-penalised without collecting gender. Under DPDP 2023 we will support notice, consent, access, correction, erasure (including vector deletion plus crypto-shredded backups) and grievance; several implementing rules are still being notified, so counsel must confirm retention and cross-border points.",
 "Cost: using my expected CTC of INR 4 lakh/year and a 10% hardware replacement reserve, the three-year TCO is about INR 52.0 lakh on one GPU (INR 538 per 1,000 chats) vs INR 105.6 lakh for the cloud API-only plan (INR 1,092 per 1,000 chats); break-even is roughly 1.6 million chats, i.e. under six months. At a senior-engineer cost of INR 18 lakh/year the same plan is INR 94.0 lakh, so the conclusion is robust to people cost. Spare GPU hours at night (about 2-3 per full re-rank, under 1 hour per week for new resumes) can be rented at INR 1,200-1,800 per GPU-hour under strict tenant isolation.",
 "Plan: 14 weeks from 1 December 2026 to 15 March 2027, with a go/no-go test on a 500-question golden set. I ask the founder to decide this week on (i) the refusal policy (no guessed numbers), (ii) the second GPU contingent on the result-day load test, and (iii) funding two counsellors for three weeks to build the golden set.",
]
for p in exec_summary:
    pdf.multi_cell(0, 4.2, p)
    pdf.ln(1.5)

# Page 2+
pdf.add_page()
pdf.set_font("Helvetica", "B", 12)
pdf.cell(0, 7, "Part A - Situation and assumptions", ln=True)
pdf.set_font("Helvetica", "", 9.5)
atext = [
 "The founder has already bought one RTX 6000 48 GB workstation and needs Counsellor Assist and Hirrx Match live by 15 March 2027. Personal data must not leave the building; a wrong fee figure is worse than no answer; every recommendation must be costed in rupees. The consultant's pilot is the baseline: recall@5 0.71, 9.3% of answers with an uncited number, 14 wrong fee/bond answers in 300, and fairness gaps in Hirrx.",
 "Assumptions I use throughout: one chat = 6 model requests; a result-day worst hour carries 25% of that day's turns (the 70% peak window is 4 hours); 240 normal days, 122 season days and 3 result days per year; memory GB = GiB; 10% of VRAM is runtime overhead; my current CTC is INR 2.5 lakh/year and my expected CTC is INR 4 lakh/year (the plan uses 4 lakh), and the junior starts in April 2027; hardware replacement reserve is 10% of capital. The 96 GB sensitivity is in B1.",
]
for p in atext:
    pdf.multi_cell(0, 4.2, p)
    pdf.ln(1.5)

pdf.set_font("Helvetica", "B", 12)
pdf.cell(0, 7, "Part B - Systems arithmetic", ln=True)
pdf.set_font("Helvetica", "", 9.5)
btext = [
 "B1. KV cache per token = 2 x layers x KV heads x head_dim x bytes. Model L: 2*64*8*128 = 131,072 elements -> 256 KiB at 16-bit, 128 KiB at 8-bit. Model XL: 2*80*8*128 = 163,840 elements -> 320 KiB at 16-bit, 160 KiB at 8-bit. After 4-bit weights and 10% runtime overhead, available VRAM is 48 - 19.0 - 4.8 = 24.2 GB for L and 48 - 40.5 - 4.8 = 2.7 GB for XL. Concurrent 3,500-token sequences: L 28 (16-bit KV) / 56 (8-bit KV); XL 2 / 5. Conclusion: XL does not fit a useful batch; L with 8-bit KV is the largest model that leaves real concurrency. On a 96 GB card, XL would leave about 45.9 GB for KV after 40.5 GB weights and 10% overhead: about 43 sequences at 16-bit KV and 86 at 8-bit KV. That removes the memory constraint, but XL's 15 tokens/s single-stream decode and lower aggregate throughput still make result-day latency worse than L; a 96 GB card is a memory upgrade, not a throughput upgrade.",
 "B2. Result day = 60,000 chats x 6 turns = 360,000 requests. Taking the worst hour as 25% of the day's turns gives 90,000 requests/hour = 25 rps, 80,000 prompt tokens/s and 7,000 output tokens/s. Exhibit 3's single-stream decode speed (36 tokens/s for L) is a latency number for one user, not a capacity number: with continuous batching the GPU keeps the weights resident and batches the decode step across requests, and prefix caching removes repeated system and retrieval prefixes. My capacity estimate for L 4-bit under continuous batching is 200-300 aggregate tokens/s (the assumption I am least sure of; it depends on batch size and KV paging). Even on that optimistic estimate, 7,000 output tokens/s is 20-35x above one card, so result-day traffic must be queued, cached and partly served by Model S. At 250 tokens/s one card completes about 0.9 answers/s against 25 rps offered; even at 500 tokens/s it is about 1.8 answers/s, so the 5% queue allowance is not achievable for all result-day traffic on one card. TTFT is less binding than decode: prefix caching removes the repeated system/retrieval prefix, and batched prefill should keep p95 TTFT under 2.5 s in season; on result day the queue dominates. Normal days (about 0.6 rps, 175 output tokens/s) fit on L. Season peak is about 9.2 rps and 2,567 output tokens/s; routing 80% of simple questions to S leaves about 513 tokens/s on L, while S must handle about 2,054 tokens/s (S has 86 sequences at 16-bit KV and 118 tokens/s single-stream, so this is plausible but must be load-tested). Result day (25 rps, 7,000 tokens/s) still exceeds one card.",
 "B3. Hirrx backlog: embedding 240,000 resumes at 200 docs/s = 0.33 GPU-hours; cross-encoder reranking of about 350,000 candidate pairs at 50 pairs/s = 1.94 GPU-hours; total about 2.3 GPU-hours for a full re-rank, plus under 0.5 GPU-hour per week for 4,000 new resumes. Schedule: full re-rank over 2-3 nights from 11 PM to 7 AM, new resumes nightly, explanations generated on demand so the batch stays inside the window. Chat traffic peaks 7-11 PM, so the batch does not collide with it.",
 "B4. Recommendation: Model L 4-bit + 8-bit KV cache for NEET answers (quality 81% vs 72% for M), Model S 8B for routing, rewriting and Hirrx explanations. Cost of the choice: versus Model M, L has about 2x lower single-stream decode (36 vs 74 tokens/s) and about half the concurrency (28 vs 64 sequences at 16-bit KV), but gains 9 quality points and better citation fidelity; versus XL, L gives up 3 quality points but gains 2.4x single-stream decode and usable concurrency. For a 280-token answer the decode floor is about 7.8 s for L vs 3.8 s for M, so L is close to the 9 s target and M is the safer latency choice. The extra GPU energy for L is about INR 13 per 1,000 turns at INR 9.80/kWh, which is negligible against a INR 538 per 1,000-chat platform cost; the real cost is capacity, because L needs roughly twice the GPU-hours and therefore drives the second-GPU decision. I would validate 8-bit KV on the golden set and revert to 16-bit KV if quality drops by more than one point. I would ask for the second GPU if the result-day load test shows p95 full-answer latency above 9 s after caching and the S fallback, or if we need 8-bit weights for audit.",
]
for p in btext:
    pdf.multi_cell(0, 4.2, p)
    pdf.ln(1.5)

pdf.set_font("Helvetica", "B", 12)
pdf.cell(0, 7, "Part C - Retrieval and evaluation", ln=True)
pdf.set_font("Helvetica", "", 9.5)
ctext = [
 "C1. Document pipeline: scheduled crawlers fetch MCC, state notices, NMC seat matrices, fee gazettes and prospectuses; raw files are stored immutably with SHA-256, URL and fetch time. Scanned PDFs are OCR'd; tables are extracted with header repetition. Each document carries source, authority, state, quota, college, session year, type, effective date and status (active/superseded). Metadata filters on state, quota, college and session are applied before ranking; indexes are partitioned by session year, and retrieval defaults to the active session and never mixes years unless asked. Superseded documents are removed from the active index but retained for audit. Chunks are 512-768 tokens with 64-token overlap; tables stay intact with repeated headers and row-level metadata.",
 "C2. Roman-script Hindi/Bengali: (a) transliteration to native script then retrieval (+10-20 ms, +0.15-0.25 recall@5 for Bengali Roman); (b) multilingual embeddings (+0.08-0.12 recall, no extra step, +0-10 ms); (c) hybrid BM25 + dense + cross-encoder reranker (+0.20 recall, +80-150 ms); (d) LLM query rewriting (+0.25 recall, +200-400 ms and hallucination risk). I recommend (c) with (d) only for low-confidence queries: overall recall@5 0.71 to about 0.85, Bengali Roman 0.52 to about 0.78. Odia/other (3%) uses the same multilingual encoder and falls back to English or a human counsellor when confidence is low.",
 "C3. Release gate (must not go live below): recall@5 >=0.85 (>=0.80 Roman script), nDCG@10 >=0.80, citation precision >=0.98, numeric faithfulness >=0.995, refusal accuracy on unanswerable >=0.95, p95 TTFT <=2.5 s, p95 full answer <=9 s at season load, hallucination rate <=0.5%. Golden set: week 1 sample and label 500 questions with two counsellors (target Cohen's kappa >=0.70, adjudicate disagreements); week 2 run and error-analyse; week 3 freeze, version and add adversarial cases. Numeric guard: extract every number from the answer and require each to appear verbatim in a cited chunk; otherwise block and return a refusal or a regenerated answer.",
 "C4. Against the founder's quote. A wrong fee or bond figure can cost a family INR 5-10 lakh through a broker or a forfeited seat, and one viral wrong-fee screenshot can cost NEET.info a counselling season's trust and a consumer complaint. A refusal costs a delayed answer and perhaps a INR 200-500 human-counsellor escalation, which is three to four orders of magnitude cheaper than the error. 'Closest answer' turns uncertainty into false confidence that a family cannot verify. Refuse, cite the official notice, and offer a human counsellor; if helpfulness is required, give a range only when the source itself states a range, and never invent a point estimate.",
]
for p in ctext:
    pdf.multi_cell(0, 4.2, p)
    pdf.ln(1.5)

pdf.add_page()
pdf.set_font("Helvetica", "B", 12)
pdf.cell(0, 7, "Part D - Hirrx Match", ln=True)
pdf.set_font("Helvetica", "", 9.5)
dtext = [
 "D1. Architecture: structured extraction (degree, speciality, experience, registration, publications, location, gaps) via rules plus a small LLM; hard NMC eligibility filters (qualification, registration, minimum experience) before scoring; multilingual embeddings for semantic similarity; cross-encoder rerank of top candidates; LLM explanation generated from structured features only. Learned parts: extraction, embeddings, reranker (trained on recruiter labels). Rules: eligibility, score weights, fairness constraints. Reason: auditability and legal defensibility for hiring.",
 "D2. Diagnoses: women 27% vs 41% in the pool gives a selection-rate ratio of 0.66, below the 0.8 four-fifths threshold; top-college share 58% vs 19% is overrepresentation. The pilot's precision@10 of 0.64 with 23% recruiter disagreement means the labels themselves need adjudication before any fairness claim. Measure selection-rate ratio and exposure parity at top-k; threshold ratio >=0.8 and top-k share within 10 points of pool after controlling for qualifications. Fixes: (1) remove or neutralise college-prestige proxies and reweight toward skills and experience; (2) stratified recruiter labels and a fairness-regularised pairwise ranker. Maternity, illness and caregiving gaps: parse gap reason, set penalty to zero for those reasons, never infer gender, and let candidates label gaps optionally; unexplained gaps get a small neutral penalty. The 11-year ICU doctor ranked 212th is exactly this failure: a maternity gap was treated as a quality signal, so gap reason must be excluded from the score and from the explanation unless it is job-relevant.",
 "D3. DPDP 2023: Hirrx must provide notice, consent, purpose limitation, access, correction, erasure and grievance redressal. Erasure must cover raw resumes, parsed profiles, embedding vectors, index entries, caches, logs and backups; because backups cannot be edited in place, use per-user encryption keys and delete the key (crypto-shredding) and document retention. Vector deletion: remove by ID and compact/rebuild affected shards; HNSW needs tombstones plus periodic rebuild. Unclear points to verify with counsel: exact retention periods, children's data, significant data fiduciary obligations, and cross-border transfer conditions, because several implementing rules are still being notified.",
]
for p in dtext:
    pdf.multi_cell(0, 4.2, p)
    pdf.ln(1.5)

pdf.set_font("Helvetica", "B", 12)
pdf.cell(0, 7, "Part E - Prototype and Part F - Cost", ln=True)
pdf.set_font("Helvetica", "", 9.5)
etext = [
 "Part E delivered in the repository: 28 synthetic documents (27 active + 1 superseded audit copy; fees for 6 colleges x 2 sessions, 4 bond rules, seat matrices, noise), 40 questions (12 Roman-script, 10 unanswerable), hybrid BM25 + multilingual dense retrieval with RRF and session filter, numeric guard with unit tests, 30 resumes and 5 jobs with fairness report and a maternity-gap non-penalty check. One command (make demo) runs tests and the full demo. Result on the synthetic golden-style set (not production evidence): recall@5 1.0, MRR 0.967, citation precision 0.933, numeric faithfulness 1.0, refusal accuracy 1.0. Known unfixed failure: generic bond questions retrieve several bond rules and MRR stays below 1.0 until a cross-encoder reranker is added.",
 "Part F. Three-year TCO at my expected CTC of INR 4 lakh/year, with a 10% hardware replacement reserve (INR 1.69 lakh, enough for one out-of-warranty GPU/PSU event or a loaner): on-prem one GPU about INR 52.0 lakh (INR 538 per 1,000 chats); with a second GPU about INR 61.9 lakh (INR 640 per 1,000 chats); cloud API-only about INR 105.6 lakh (INR 1,092 per 1,000 chats); cloud plus the same people about INR 135.2 lakh. At a senior-engineer CTC of INR 18 lakh/year the on-prem one-GPU plan is INR 94.0 lakh, so the build decision does not depend on a low salary assumption. Cost per resume ranked is about INR 1.2 if 20% of platform cost is allocated to Hirrx (about INR 6.0 if all cost is allocated to resumes; marginal batch power is under INR 0.01). Break-even of on-prem capital against the cloud API premium is about 1.6 million chats (under six months at current volume). Spare GPU hours: roughly 2.3 per full re-rank and under 0.5 per week thereafter; rent at INR 1,200-1,800 per GPU-hour only with per-tenant containers, no network egress, encrypted volumes, audit logs and a contractual no-training clause.",
]
for p in etext:
    pdf.multi_cell(0, 4.2, p)
    pdf.ln(1.5)

pdf.set_font("Helvetica", "B", 12)
pdf.cell(0, 7, "Part G - Recommendation", ln=True)
pdf.set_font("Helvetica", "", 9.5)
gtext = [
 "G1. I will build Counsellor Assist on Model L 4-bit with 8-bit KV cache and Hirrx Match on Model S plus a cross-encoder, on the existing workstation, for about INR 52 lakh over three years at my expected CTC, reaching roughly 81% fully-correct-and-cited answers on NEET questions and a 0.995 numeric-faithfulness rate, live by 15 March 2027. I ask the founder to decide this week on the refusal policy, the contingent second GPU, and funding two counsellors for the golden set.",
 "G2. The thing I think is wrong: the consultant's 'good enough, the model will fill gaps' dismissal of 0.71 recall. With 9.3% of answers already containing a number not in the retrieved context and 14 wrong fee or bond figures in 300 questions, retrieval gaps become wrong numbers given to families. I would tell the founder directly that retrieval quality, not model size, is the product risk, and that we should not ship until numeric faithfulness is above 99.5%.",
]
for p in gtext:
    pdf.multi_cell(0, 4.2, p)
    pdf.ln(1.5)

pdf.add_page()
pdf.set_font("Helvetica", "B", 10)
pdf.cell(0, 6, "Appendix - key numbers", ln=True)
pdf.set_font("Helvetica", "", 8.5)
# KV table
pdf.cell(0, 4, "KV cache and concurrency (3,500-token sequences, 48 GB VRAM, 4-bit weights, 10% overhead):", ln=True)
kv = [["Model", "KV/token 16-bit", "KV/token 8-bit", "Available VRAM", "Seqs 16-bit", "Seqs 8-bit"],
      ["L 32B", "256 KiB", "128 KiB", "24.2 GB", "28", "56"],
      ["XL 70B", "320 KiB", "160 KiB", "2.7 GB", "2", "5"]]
for row in kv:
    for cell in row:
        pdf.cell(30, 4, cell, border=1)
    pdf.ln()
pdf.ln(2)
pdf.cell(0, 4, "Three-year TCO (INR lakh):", ln=True)
tco = [["Plan", "Capital", "Power+upkeep", "People", "Replacement", "Cloud API", "Total"],
       ["On-prem x1", "16.9", "3.81", "29.6", "1.69", "0", "52.0"],
       ["On-prem x2", "25.8", "4.20", "29.6", "2.58", "0", "61.9"],
       ["Cloud API only", "0", "0", "0", "0", "105.6", "105.6"],
       ["Cloud + people", "0", "0", "29.6", "0", "105.6", "135.2"]]
for row in tco:
    for cell in row:
        pdf.cell(25, 4, cell, border=1)
    pdf.ln()
pdf.ln(2)
pdf.set_font("Helvetica", "B", 10)
pdf.cell(0, 6, "14-week plan (summary)", ln=True)
pdf.set_font("Helvetica", "", 9)
plan = [
 "W1: source inventory, crawlers, storage schema, SHA-256 audit trail. W2: OCR, table extraction, session/quota metadata, supersession. W3: chunking, BM25, dense index, RRF. W4: Roman-script handling, query rewriting, metadata filters. W5: Model L serving, continuous batching, prefix cache. W6: latency tuning, queue policy, S fallback. W7: numeric guard, citation verifier, refusal path. W8: 500-question golden set v1 with two counsellors. W9: evaluation harness, error analysis, release gate. W10: Hirrx extraction, NMC eligibility rules, scoring. W11: cross-encoder, fairness audit, DPDP erasure drill. W12: result-day load test, second-GPU decision. W13: security review, backups, runbooks, monitoring. W14: launch rehearsal and go/no-go.",
 "Biggest risks: (1) result-day load exceeds one card - mitigated by caching, S fallback and the contingent second GPU; (2) retrieval recall on Roman-script queries - mitigated by hybrid retrieval and rewriting; (3) legal/DPDP interpretation - mitigated by counsel review. Go/no-go: golden set meets all thresholds, load test meets p95, and erasure drill succeeds.",
]
for p in plan:
    pdf.multi_cell(0, 4, p)
    pdf.ln(1)

out = ROOT / "docs" / "design_note.pdf"
pdf.output(str(out))
print("pages:", pdf.page_no())