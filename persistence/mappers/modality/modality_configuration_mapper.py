from typing import Optional
from domain.modality.modality_configuration import ModalityConfiguration
from domain.enums.score_type import ScoreType
from domain.enums.tiebreak_mode import TiebreakMode
from persistence.model.modality.modality_configuration_entity import ModalityConfigurationEntity

class ModalityConfigurationMapper:
    def to_domain(self, entity: Optional[ModalityConfigurationEntity]) -> Optional[ModalityConfiguration]:
        if entity is None:
            return None

        return ModalityConfiguration(
            id=entity.id,
            modality_id=entity.modality_id,
            num_periods=entity.num_periods,
            period_durations_minutes=entity.period_durations_minutes,
            score_type=ScoreType(entity.score_type) if entity.score_type else None,
            tiebreak_mode=TiebreakMode(entity.tiebreak_mode) if entity.tiebreak_mode else None,
            overtime_duration_minutes=entity.overtime_duration_minutes,
            metadata=entity.metadata_json,
            created_at=entity.created_at,
            modified_at=entity.modified_at,
            active=entity.active
        )

    def to_entity(self, domain: ModalityConfiguration) -> ModalityConfigurationEntity:
        if domain is None:
            return None

        return ModalityConfigurationEntity(
            id=domain.id,
            modality_id=domain.modality_id,
            num_periods=domain.num_periods,
            period_durations_minutes=domain.period_durations_minutes,
            score_type=domain.score_type.value if domain.score_type else None,
            tiebreak_mode=domain.tiebreak_mode.value if domain.tiebreak_mode else None,
            overtime_duration_minutes=domain.overtime_duration_minutes,
            metadata_json=domain.metadata,
            created_at=domain.created_at,
            modified_at=domain.modified_at,
            active=domain.active
        )