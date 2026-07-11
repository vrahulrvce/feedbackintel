from .embedder import embed, embed_batch
from .store import VectorStore


async def index_items(items: list[dict], store: VectorStore) -> int:
    """Embed and store a batch of feedback metadata dicts."""
    texts = [item["content"] for item in items]
    vecs = await embed_batch(texts)
    return await store.add(items, vecs)


async def retrieve(
    query: str,
    store: VectorStore,
    k: int = 10,
    source_filter: str | None = None,
    min_rating: int | None = None,
) -> list[dict]:
    vec = await embed(query)
    return await store.search(vec, k=k, source_filter=source_filter, min_rating=min_rating)
