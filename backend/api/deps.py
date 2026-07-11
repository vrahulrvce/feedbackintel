from typing import Annotated

from fastapi import Depends
from sqlalchemy.ext.asyncio import AsyncSession

from database import get_db
from rag.store import VectorStore

_store: VectorStore | None = None


def set_store(store: VectorStore) -> None:
    global _store
    _store = store


def get_store() -> VectorStore:
    assert _store is not None
    return _store


DB = Annotated[AsyncSession, Depends(get_db)]
Store = Annotated[VectorStore, Depends(get_store)]
