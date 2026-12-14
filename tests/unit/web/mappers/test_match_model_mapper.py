from unittest.mock import MagicMock
from uuid import uuid4

import pytest

from domain.enums.match_category import MatchCategory
from domain.enums.match_status import MatchStatus
from domain.enums.match_type import MatchType
from domain.match.match import Match
from web.mappers.match_model_mapper import MatchModelMapper


@pytest.mark.unit
class TestMatchModelMapperLocation:
    def test_list_item_carries_location(self):
        mapper = MatchModelMapper(MagicMock())
        match = Match(
            id=uuid4(),
            bracket_id=uuid4(),
            match_type=MatchType.REGULAR,
            match_category=MatchCategory.GROUP,
            status=MatchStatus.SCHEDULED,
            location="Ginásio",
        )

        response = mapper.to_list_response([match], {}, {}, {}, 1, 1, 20)

        assert response.items[0].location == "Ginásio"
