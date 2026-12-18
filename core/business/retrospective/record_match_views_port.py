from abc import ABC, abstractmethod

from core.context import Context


class RecordMatchViewsPort(ABC):
    @abstractmethod
    async def execute(self, context: Context) -> bool:
        pass
