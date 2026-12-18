from abc import ABC, abstractmethod

from core.context import Context


class GetMyRetrospectivePort(ABC):
    @abstractmethod
    async def execute(self, context: Context) -> dict | None:
        pass
