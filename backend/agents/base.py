from abc import ABC, abstractmethod


class BaseAgent(ABC):
    name: str = "base"

    @abstractmethod
    async def run(self, state: dict) -> dict:
        """Receive shared state dict, return it updated."""
        ...
