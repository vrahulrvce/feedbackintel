import httpx
import numpy as np

from config import settings


async def embed(text: str) -> np.ndarray:
    async with httpx.AsyncClient() as client:
        r = await client.post(
            f"{settings.ollama_url}/api/embeddings",
            json={"model": settings.embed_model, "prompt": text},
            timeout=30.0,
        )
        r.raise_for_status()
        vec = np.array(r.json()["embedding"], dtype=np.float32)
        vec /= np.linalg.norm(vec)
        return vec


async def embed_batch(texts: list[str]) -> list[np.ndarray]:
    return [await embed(t) for t in texts]
