"""
Vector store that keeps full feedback metadata alongside each embedding.
This lets retrievals carry source/rating/date context directly into the
synthesizer prompt so it can produce cited, attributed insight reports.
"""
import asyncio
import os
import pickle

import faiss
import numpy as np

FAISS_INDEX_PATH = os.path.join(os.path.dirname(__file__), "..", "feedbackintel.faiss")
FAISS_META_PATH  = os.path.join(os.path.dirname(__file__), "..", "feedbackintel_meta.pkl")


class VectorStore:
    def __init__(self) -> None:
        self._index: faiss.Index | None = None
        self._dim: int | None = None
        self._items: list[dict] = []   # metadata row per embedding (parallel to FAISS rows)
        self._lock = asyncio.Lock()

    def save(self) -> None:
        if self._index is None or self._index.ntotal == 0:
            return
        faiss.write_index(self._index, os.path.abspath(FAISS_INDEX_PATH))
        with open(os.path.abspath(FAISS_META_PATH), "wb") as f:
            pickle.dump(self._items, f)

    def load(self) -> bool:
        """Try to load index from disk. Returns True if successful."""
        idx_path = os.path.abspath(FAISS_INDEX_PATH)
        meta_path = os.path.abspath(FAISS_META_PATH)
        if not os.path.exists(idx_path) or not os.path.exists(meta_path):
            return False
        try:
            index = faiss.read_index(idx_path)
            with open(meta_path, "rb") as f:
                items = pickle.load(f)
            if index.ntotal != len(items):
                return False
            self._index = index
            self._dim = index.d
            self._items = items
            return True
        except Exception:
            return False

    def _init(self, dim: int) -> None:
        self._dim = dim
        self._index = faiss.IndexFlatIP(dim)

    async def add(self, items: list[dict], vecs: list[np.ndarray]) -> int:
        """
        items: list of dicts with keys id, content, source, rating, category, source_date
        vecs:  normalized float32 embeddings, parallel to items
        """
        async with self._lock:
            if self._index is None:
                self._init(len(vecs[0]))
            self._index.add(np.stack(vecs).astype(np.float32))
            self._items.extend(items)
            return len(items)

    async def search(
        self,
        vec: np.ndarray,
        k: int = 10,
        source_filter: str | None = None,
        min_rating: int | None = None,
    ) -> list[dict]:
        if self._index is None or self._index.ntotal == 0:
            return []

        # Over-fetch so filters still return k results
        fetch_k = min(k * 4, self._index.ntotal)
        scores, indices = self._index.search(vec.reshape(1, -1), k=fetch_k)

        results: list[dict] = []
        for score, idx in zip(scores[0], indices[0]):
            if idx < 0:
                continue
            item = self._items[idx]
            if source_filter and item.get("source") != source_filter:
                continue
            if min_rating is not None and (item.get("rating") or 0) < min_rating:
                continue
            results.append({**item, "score": float(score)})
            if len(results) >= k:
                break

        return results

    @property
    def total(self) -> int:
        return self._index.ntotal if self._index else 0
