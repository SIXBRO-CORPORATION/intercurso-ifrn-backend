from sqlalchemy import Column, ForeignKey, UniqueConstraint, UUID as SQLUUID

from persistence.model.abstract_entity import AbstractEntity


class MatchViewEntity(AbstractEntity):
    __tablename__ = "match_views"
    __table_args__ = (UniqueConstraint("user_id", "match_id", name="uq_match_views_user_match"),)

    user_id = Column(SQLUUID, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    match_id = Column(SQLUUID, ForeignKey("matches.id", ondelete="CASCADE"), nullable=False, index=True)
