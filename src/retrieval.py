"""Hybrid retrieval: BM25 + dense embeddings fused with RRF."""

from __future__ import annotations

import math
import re
from collections import defaultdict
from dataclasses import dataclass
from typing import Any

import numpy as np
import torch
from transformers import AutoModel, AutoTokenizer


@dataclass
class RetrievedItem:
    chunk_id: str
    doc_id: str
    text: str
    metadata: dict[str, Any]
    score: float


def tokenize(text: str) -> list[str]:
    return re.findall(r"\w+", text.lower())


class BM25:
    def __init__(self, k1: float = 1.5, b: float = 0.75) -> None:
        self.k1 = k1
        self.b = b
        self.doc_freqs: dict[str, int] = defaultdict(int)
        self.doc_lengths: list[int] = []
        self.avg_dl: float = 0.0
        self.tf: list[dict[str, int]] = []
        self.N: int = 0

    def fit(self, documents: list[str]) -> None:
        self.N = len(documents)
        self.tf = []
        self.doc_lengths = []
        for doc in documents:
            tokens = tokenize(doc)
            self.doc_lengths.append(len(tokens))
            counts: dict[str, int] = defaultdict(int)
            for t in tokens:
                counts[t] += 1
            self.tf.append(dict(counts))
            for t in set(tokens):
                self.doc_freqs[t] += 1
        self.avg_dl = sum(self.doc_lengths) / max(self.N, 1)

    def score(self, query: str, index: int) -> float:
        q_tokens = tokenize(query)
        dl = self.doc_lengths[index]
        tf = self.tf[index]
        total = 0.0
        for t in q_tokens:
            if t not in tf:
                continue
            df = self.doc_freqs.get(t, 0)
            idf = math.log((self.N - df + 0.5) / (df + 0.5) + 1.0)
            freq = tf[t]
            denom = freq + self.k1 * (1 - self.b + self.b * dl / max(self.avg_dl, 1e-9))
            total += idf * freq * (self.k1 + 1) / denom
        return total

    def top(self, query: str, k: int) -> list[tuple[int, float]]:
        scores = [(i, self.score(query, i)) for i in range(self.N)]
        scores.sort(key=lambda x: x[1], reverse=True)
        return scores[:k]


class DenseEmbedder:
    def __init__(self, model_name: str = "sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2") -> None:
        self.tokenizer = AutoTokenizer.from_pretrained(model_name)
        self.model = AutoModel.from_pretrained(model_name)
        self.model.eval()

    @torch.no_grad()
    def encode(self, texts: list[str]) -> np.ndarray:
        if not texts:
            return np.zeros((0, 1), dtype=np.float32)
        enc = self.tokenizer(texts, padding=True, truncation=True, max_length=256, return_tensors="pt")
        out = self.model(**enc)
        mask = enc["attention_mask"].unsqueeze(-1).expand(out.last_hidden_state.size()).float()
        summed = (out.last_hidden_state * mask).sum(dim=1)
        counts = mask.sum(dim=1).clamp(min=1e-9)
        emb = summed / counts
        emb = torch.nn.functional.normalize(emb, p=2, dim=1)
        return emb.cpu().numpy().astype(np.float32)


class HybridRetriever:
    def __init__(self, embedder: DenseEmbedder | None = None) -> None:
        self.embedder = embedder or DenseEmbedder()
        self.chunks: list[dict[str, Any]] = []
        self.bm25: BM25 | None = None
        self.dense_matrix: np.ndarray | None = None

    def index(self, chunks: list[dict[str, Any]]) -> None:
        self.chunks = chunks
        texts = [c["text"] for c in chunks]
        self.bm25 = BM25()
        self.bm25.fit(texts)
        self.dense_matrix = self.embedder.encode(texts)

    def _filter_indices(self, metadata_filter: dict[str, Any] | None) -> list[int]:
        if not metadata_filter:
            return list(range(len(self.chunks)))
        out = []
        for i, c in enumerate(self.chunks):
            md = c.get("metadata", {})
            ok = True
            for key, value in metadata_filter.items():
                if key == "session" and md.get("session") == "all":
                    continue
                if md.get(key) != value:
                    ok = False
                    break
            # active status filter by default
            if md.get("status") == "superseded":
                ok = False
            if ok:
                out.append(i)
        return out

    def search(self, query: str, k: int = 5, metadata_filter: dict[str, Any] | None = None) -> list[RetrievedItem]:
        candidate_idx = self._filter_indices(metadata_filter)
        if not candidate_idx:
            return []

        # BM25 ranks among all, then filter
        bm25_top = self.bm25.top(query, len(self.chunks)) if self.bm25 else []
        bm25_rank = {i: r for r, (i, _) in enumerate(bm25_top)}

        # Dense
        q_emb = self.embedder.encode([query])[0]
        dense_scores = self.dense_matrix @ q_emb if self.dense_matrix is not None else np.zeros(len(self.chunks))
        dense_order = sorted(range(len(self.chunks)), key=lambda i: dense_scores[i], reverse=True)
        dense_rank = {i: r for r, i in enumerate(dense_order)}

        # RRF over candidates
        rrf: dict[int, float] = defaultdict(float)
        for i in candidate_idx:
            if i in bm25_rank:
                rrf[i] += 1.0 / (60 + bm25_rank[i])
            if i in dense_rank:
                rrf[i] += 1.0 / (60 + dense_rank[i])

        ranked = sorted(candidate_idx, key=lambda i: rrf[i], reverse=True)[:k]
        results = []
        for i in ranked:
            c = self.chunks[i]
            results.append(
                RetrievedItem(
                    chunk_id=c["chunk_id"],
                    doc_id=c["doc_id"],
                    text=c["text"],
                    metadata=c.get("metadata", {}),
                    score=float(rrf[i]),
                )
            )
        return results
