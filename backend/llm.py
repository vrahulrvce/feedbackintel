import httpx
from config import settings


async def generate(prompt: str) -> str:
    async with httpx.AsyncClient() as client:
        r = await client.post(
            f"{settings.ollama_url}/api/generate",
            json={"model": settings.llm_model, "prompt": prompt, "stream": False},
            timeout=180.0,
        )
        r.raise_for_status()
        return r.json()["response"].strip()
