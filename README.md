# Private LLM Platform Prototype (Part E)

Grounded Q&A for NEET.info and resume-job matching for Hirrx, runnable on CPU.

## Run
`make demo` (or `python3 run.py` after `pip install -r requirements.txt`). The first run downloads the open-weight multilingual encoder (~470 MB).

## What is real
- Synthetic data (25+ docs, 40 questions, 30 resumes, 5 jobs) generated in `src/data_generation.py` and written to `data/*.json`
- Hybrid BM25 + dense retrieval with RRF and session-year filter (`src/retrieval.py`)
- Numeric faithfulness guard with unit tests (`src/numeric_guard.py`, `tests/`)
- Resume scoring, fairness report, maternity-gap non-penalty (`src/resume_matcher.py`)

## What is stubbed
- Answer generator is extractive (uses retrieved chunk text) instead of an LLM; no paid APIs are called.
- Dense encoder is `paraphrase-multilingual-MiniLM-L12-v2` (open-weight, <=8B).
- Resume extraction is rule-based over structured synthetic fields.

## Limitations
- Answer generator is extractive, not generative; no LLM is run.
- Refusal uses a small out-of-scope marker list plus retrieval thresholds; a production system needs a trained answerability classifier.
- Fairness report uses an overall candidate-quality ranking (top-10) because only ~6 resumes match each specialty in the 30-resume synthetic set.
- Dense retrieval quality depends on the open-weight multilingual encoder.

## With two more weeks
- Add a local 8B generator with citation-constrained decoding, OCR for scanned PDFs, and a 500-question golden set.
