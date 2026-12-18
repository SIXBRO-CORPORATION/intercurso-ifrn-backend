from domain.enums.follow_target import FollowTarget
from domain.messaging.follow import Follow
from domain.messaging.notification_preference import NotificationPreference
from persistence.model.messaging.follow_entity import FollowEntity
from persistence.model.messaging.notification_preference_entity import NotificationPreferenceEntity

_BASE = ("id", "created_at", "modified_at", "deleted_at", "active", "user_id")
_FOLLOW = (*_BASE, "target_id", "notify_start", "notify_score", "notify_result")
_PREFERENCE = (*_BASE, "quiet_during_class", "team_updates")


def _fields(source, names) -> dict:
    # None fica de fora para os defaults da entidade valerem.
    return {name: value for name in names if (value := getattr(source, name)) is not None}


class FollowMapper:
    def to_domain(self, entity: FollowEntity) -> Follow:
        return Follow(**_fields(entity, _FOLLOW), target_type=FollowTarget(entity.target_type))

    def to_entity(self, follow: Follow) -> FollowEntity:
        return FollowEntity(**_fields(follow, _FOLLOW), target_type=follow.target_type.value)

    def preference_to_domain(self, entity: NotificationPreferenceEntity) -> NotificationPreference:
        return NotificationPreference(**_fields(entity, _PREFERENCE))

    def preference_to_entity(self, preference: NotificationPreference) -> NotificationPreferenceEntity:
        return NotificationPreferenceEntity(**_fields(preference, _PREFERENCE))
