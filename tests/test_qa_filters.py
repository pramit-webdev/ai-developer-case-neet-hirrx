from src.data_generation import generate_documents
from src.qa import detect_session, docs_to_chunks
from src.retrieval import HybridRetriever


def test_detect_session() -> None:
    assert detect_session("What is the fee for 2025-26?") == "2025-26"
    assert detect_session("What is the fee?") is None


def test_superseded_docs_are_not_indexed() -> None:
    docs = generate_documents()
    chunks = docs_to_chunks(docs)
    ids = {c["doc_id"] for c in chunks}
    assert "FEE-cmc-vellore-2025-26-old" not in ids
    assert "FEE-cmc-vellore-2026-27" in ids


def test_session_filter_keeps_all_session_bond_rules() -> None:
    docs = generate_documents()
    chunks = docs_to_chunks(docs)
    retriever = HybridRetriever.__new__(HybridRetriever)
    retriever.chunks = chunks
    kept = retriever._filter_indices({"session": "2026-27"})
    kept_ids = {chunks[i]["doc_id"] for i in kept}
    assert "BOND-02" in kept_ids
    assert "FEE-cmc-vellore-2026-27" in kept_ids
    assert "FEE-cmc-vellore-2025-26" not in kept_ids
