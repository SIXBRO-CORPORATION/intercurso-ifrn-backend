from sqlalchemy import Boolean, Column, ForeignKey, String, UniqueConstraint, UUID as SQLUUID

from persistence.model.abstract_entity import AbstractEntity


class FollowEntity(AbstractEntity):
    __tablename__ = "follows"
    __table_args__ = (
        UniqueConstraint("user_id", "target_type", "target_id", name="uq_follows_user_target"),
    )

    user_id = Column(SQLUUID, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    target_type = Column(String(10), nullable=False)
    target_id = Column(SQLUUID, nullable=False, index=True)
    notify_start = Column(Boolean, nullable=False, default=True)
    notify_score = Column(Boolean, nullable=False, default=True)
    notify_result = Column(Boolean, nullable=False, default=True)
