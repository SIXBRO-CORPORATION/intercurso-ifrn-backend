from sqlalchemy import Boolean, Column, ForeignKey, UUID as SQLUUID

from persistence.model.abstract_entity import AbstractEntity


class NotificationPreferenceEntity(AbstractEntity):
    __tablename__ = "notification_preferences"

    user_id = Column(SQLUUID, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, unique=True)
    quiet_during_class = Column(Boolean, nullable=False, default=False)
    team_updates = Column(Boolean, nullable=False, default=True)
