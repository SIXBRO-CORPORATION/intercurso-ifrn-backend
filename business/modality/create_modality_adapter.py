from uuid import UUID

from core.business.audit.audit_logger import AuditLogger
from core.business.modality.create_modality_port import CreateModalityPort
from core.context import Context
from core.persistence.modality.modality_configuration_repository_port import (
    ModalityConfigurationRepositoryPort,
)
from core.persistence.modality.modality_repository_port import ModalityRepositoryPort
from core.persistence.modality.volleyball_modality_configuration_repository_port import \
    VolleyballModalityConfigurationRepositoryPort
from domain.enums.audit_action import AuditAction
from domain.enums.modality_gender_mode import ModalityGenderMode
from domain.enums.score_type import ScoreType
from domain.enums.tiebreak_mode import TiebreakMode
from domain.exceptions.business_exception import BusinessException
from domain.modality.modality import Modality
from domain.modality.modality_configuration import ModalityConfiguration
from domain.modality.volleyball_modality_configuration import VolleyballModalityConfiguration


class CreateModalityAdapter(CreateModalityPort):
    def __init__(
        self,
        modality_repository: ModalityRepositoryPort,
        modality_configuration_repository: ModalityConfigurationRepositoryPort,
        audit_logger: AuditLogger,
        volleyball_modality_configuration_repository: VolleyballModalityConfigurationRepositoryPort,
    ):
        self.modality_repository = modality_repository
        self.modality_configuration_repository = modality_configuration_repository
        self.audit_logger = audit_logger
        self.volleyball_modality_configuration_repository = volleyball_modality_configuration_repository

    async def execute(self, context: Context) -> Modality:
        modality = context.get_data(Modality)
        configuration = context.get_property(
            "modality_configuration", ModalityConfiguration
        )
        created_by = context.get_property("created_by", UUID)

        if modality is None:
            raise BusinessException("Dados da modalidade são obrigatórios")

        if not modality.name or not modality.name.strip():
            raise BusinessException("Nome da modalidade não pode estar vazio")

        if modality.min_members is None or modality.min_members < 1:
            raise BusinessException("Mínimo de membros deve ser maior ou igual a 1")

        if modality.max_members is None or modality.max_members < modality.min_members:
            raise BusinessException(
                "Máximo de membros deve ser maior ou igual ao mínimo de membros"
            )

        if modality.gender_mode is None:
            raise BusinessException(
                "Regra de gênero da modalidade (gender_mode) é obrigatória: "
                "MALE, FEMALE ou MIXED"
            )

        if modality.gender_mode == ModalityGenderMode.MIXED:
            if modality.min_male_members is None or modality.min_male_members < 0:
                raise BusinessException(
                    "Para modalidades mistas (MIXED), min_male_members é "
                    "obrigatório e deve ser >= 0"
                )
            if modality.min_female_members is None or modality.min_female_members < 0:
                raise BusinessException(
                    "Para modalidades mistas (MIXED), min_female_members é "
                    "obrigatório e deve ser >= 0"
                )
            if (
                modality.min_male_members + modality.min_female_members
                > modality.max_members
            ):
                raise BusinessException(
                    "A soma de min_male_members e min_female_members não "
                    "pode ser maior que max_members",
                    field="max_members",
                )
            if (
                modality.min_male_members + modality.min_female_members
                > modality.min_members
            ):
                raise BusinessException(
                    "min_members deve ser suficiente para cobrir a cota "
                    "mínima de cada gênero (min_male_members + "
                    "min_female_members)",
                    field="min_members",
                )
        else:
            if modality.min_male_members is not None or modality.min_female_members is not None:
                raise BusinessException(
                    "min_male_members e min_female_members só são "
                    "aplicáveis a modalidades MIXED"
                )

        if configuration is None:
            raise BusinessException("Configuração de partida é obrigatória")

        if configuration.num_periods is None or configuration.num_periods < 1:
            raise BusinessException("Número de períodos deve ser maior ou igual a 1")

        if (
            configuration.period_durations_minutes is None
            or configuration.period_durations_minutes < 1
        ):
            raise BusinessException(
                "Duração do período deve ser maior ou igual a 1 minuto"
            )

        if configuration.score_type is None:
            raise BusinessException("Sistema de pontuação é obrigatório")

        if configuration.tiebreak_mode is None:
            raise BusinessException(
                "Regra de desempate (tiebreak_mode) é obrigatória: "
                "PENALTIES, OVERTIME ou NONE",
                field="tiebreak_mode",
            )

        overtime_duration = configuration.overtime_duration_minutes
        if configuration.tiebreak_mode == TiebreakMode.OVERTIME:
            if configuration.score_type == ScoreType.SETS:
                raise BusinessException(
                    "Modalidades por sets não têm prorrogação", field="tiebreak_mode"
                )
            if overtime_duration is None or overtime_duration < 1:
                raise BusinessException(
                    "Duração da prorrogação deve ser maior ou igual a 1 minuto",
                    field="overtime_duration_minutes",
                )
        elif overtime_duration is not None:
            raise BusinessException(
                "Duração da prorrogação só se aplica ao desempate OVERTIME",
                field="overtime_duration_minutes",
            )

        volleyball_configuration = None
        if configuration.score_type == ScoreType.SETS:
            volleyball_configuration = context.get_property(
                "volleyball_configuration", VolleyballModalityConfiguration
            )
            if volleyball_configuration is None:
                raise BusinessException(
                    "Para modalidades com sistema de pontuação por sets, é "
                    "obrigatório informar points_per_set, final_set_points e "
                    "sets_to_win"
                )
            if (
                volleyball_configuration.points_per_set is None
                or volleyball_configuration.points_per_set < 1
            ):
                raise BusinessException(
                    "points_per_set deve ser maior ou igual a 1"
                )
            if (
                volleyball_configuration.final_set_points is None
                or volleyball_configuration.final_set_points < 1
            ):
                raise BusinessException(
                    "final_set_points deve ser maior ou igual a 1"
                )
            if (
                volleyball_configuration.sets_to_win is None
                or volleyball_configuration.sets_to_win < 1
            ):
                raise BusinessException(
                    "sets_to_win deve ser maior ou igual a 1"
                )

        normalized_name = modality.name.strip()

        existing_modality = await self.modality_repository.find_by_name(
            normalized_name
        )
        if existing_modality is not None:
            raise BusinessException(
                "Já existe uma modalidade cadastrada com esse nome", field="name"
            )

        new_modality = Modality(
            name=normalized_name,
            min_members=modality.min_members,
            max_members=modality.max_members,
            gender_mode=modality.gender_mode,
            min_male_members=modality.min_male_members,
            min_female_members=modality.min_female_members,
            active=True,
        )

        saved_modality = await self.modality_repository.save(new_modality)

        new_configuration = ModalityConfiguration(
            modality_id=saved_modality.id,
            num_periods=configuration.num_periods,
            period_durations_minutes=configuration.period_durations_minutes,
            score_type=configuration.score_type,
            tiebreak_mode=configuration.tiebreak_mode,
            overtime_duration_minutes=overtime_duration,
            metadata=configuration.metadata,
            active=True,
        )
        saved_configuration = await self.modality_configuration_repository.save(
            new_configuration
        )
        context.put_property("modality_configuration", saved_configuration)

        await self.audit_logger.log(
            action=AuditAction.MODALITY_CREATED,
            description=f"Modalidade '{saved_modality.name}' cadastrada",
            actor_id=created_by,
        )

        if volleyball_configuration is not None:
            new_volleyball_configuration = VolleyballModalityConfiguration(
                modality_configuration_id=saved_configuration.id,
                points_per_set=volleyball_configuration.points_per_set,
                final_set_points=volleyball_configuration.final_set_points,
                sets_to_win=volleyball_configuration.sets_to_win,
                active=True,
            )
            saved_volleyball_configuration = (
                await self.volleyball_modality_configuration_repository.save(
                    new_volleyball_configuration
                )
            )
            context.put_property(
                "volleyball_configuration", saved_volleyball_configuration
            )

        return saved_modality
