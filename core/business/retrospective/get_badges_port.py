from abc import ABC, abstractmethod

from core.context import Context


class GetBadgesPort(ABC):
    @abstractmethod
    async def execute(self, context: Context) -> dict:
        pass
