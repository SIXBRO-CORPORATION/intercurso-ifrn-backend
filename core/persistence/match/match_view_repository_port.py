from abc import ABC, abstractmethod
from typing import List, Tuple
from uuid import UUID


class MatchViewRepositoryPort(ABC):
    @abstractmethod
    async def add(self, user_id: UUID, match_ids: List[UUID]) -> None:
        """Registra o que a pessoa viu; repetir não duplica."""

    @abstractmethod
    async def find_by_matches(self, match_ids: List[UUID]) -> List[Tuple[UUID, UUID]]:
        """Pares (usuário, partida)."""
