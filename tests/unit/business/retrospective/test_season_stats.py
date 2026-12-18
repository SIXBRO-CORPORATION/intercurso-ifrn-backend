from uuid import uuid4

import pytest

from business.retrospective import season_stats as stats
from domain.enums.event_type import EventType
from domain.enums.match_status import MatchStatus
from domain.enums.match_type import MatchType
from domain.match.match import Match
from domain.match.match_event import MatchEvent
from domain.modality.modality import Modality
from domain.season.season import Season
from domain.team.team import Team
from domain.team.team_member import TeamMember
from domain.user.user import User


def build():
    handball = Modality(id=uuid4(), name="Handebol feminino")
    chem = Team(id=uuid4(), name="Química", modality_id=handball.id)
    edif = Team(id=uuid4(), name="Edificações", modality_id=handball.id)
    ana = User(id=uuid4(), name="Ana", curso="Química")
    bia = User(id=uuid4(), name="Bia", curso="Edificações")
    fan = User(id=uuid4(), name="Thiago", curso="Química")
    chem.owner_id, edif.owner_id = ana.id, bia.id
    final = Match(
        id=uuid4(), team1_id=chem.id, team2_id=edif.id, status=MatchStatus.FINISHED,
        match_type=MatchType.FINAL, team1_score=2, team2_score=1, winner_id=chem.id,
    )

    def goal(team, user, clock):
        return MatchEvent(match_id=final.id, team_id=team.id, player_id=user.id, event_type=EventType.GOAL, clock_seconds=clock)

    data = stats.SeasonData(
        season=Season(id=uuid4(), name="Intercurso 2026", year=2026),
        modalities={handball.id: handball},
        teams={chem.id: chem, edif.id: edif},
        members={chem.id: [TeamMember(user_id=ana.id)], edif.id: [TeamMember(user_id=bia.id)]},
        users={u.id: u for u in (ana, bia, fan)},
        matches=[final],
        events={final.id: [goal(chem, ana, 60), goal(edif, bia, 120), goal(chem, ana, 1140)]},
        views=[(fan.id, final.id)],
    )
    return data, ana, bia, fan, chem, final


@pytest.mark.unit
class TestSeasonStats:
    def test_points_add_goals_wins_and_title(self):
        data, ana, bia, *_ = build()

        ranking = stats.me(data, ana.id)["athlete"]["ranking"]

        # 2 gols + 10 pela vitória + 20 pelo título
        assert ranking["points"] == 32
        assert (ranking["position"], ranking["total"]) == (1, 2)
        assert stats.me(data, bia.id)["athlete"]["ranking"]["gap"] == 31

    def test_the_winner_of_the_final_is_champion(self):
        data, *_, chem, final = build()

        assert stats.campus(data)["champions"] == [
            {"modality": "Handebol feminino", "team_id": chem.id, "team": "Química", "score": "2 x 1", "opponent": "Edificações"}
        ]

    def test_the_goal_that_turned_the_final_is_the_moment(self):
        data, ana, *_, final = build()

        athlete = stats.me(data, ana.id)["athlete"]

        assert athlete["style"] == "DECISIVE"
        assert athlete["moment"] == {"match_id": final.id, "title": "Química 2 x 1 Edificações", "minute": 19, "viewers": 1}
        assert athlete["goat"] is True

    def test_who_only_watched_gets_the_supporter_version(self):
        data, *_, fan, _, _ = build()

        mine = stats.me(data, fan.id)

        assert mine["athlete"] is None
        assert mine["supporter"] == {"watched": 1, "finals_watched": 1, "finals": 1, "course": "Química"}
        assert stats.campus(data)["courses"] == [{"name": "Química", "views": 1}]

    def test_names_are_the_only_personal_data(self):
        data, ana, *_ = build()
        ana.matricula, ana.cpf = "20261011", "11122233344"

        everything = str((stats.me(data, ana.id), stats.campus(data), stats.team(data, next(iter(data.teams)))))

        assert "20261011" not in everything and "11122233344" not in everything


@pytest.mark.unit
class TestBadges:
    def test_champion_and_goat_are_earned_and_veteran_is_in_progress(self):
        data, ana, *_ = build()

        badges = stats.badges([data], ana.id)

        earned = {b["key"]: b["years"] for b in badges["earned"]}
        assert set(earned) == {"GOAT", "CHAMPION", "CLOSED_THE_TEAM", "DECISIVE", "TOP_SCORER", "WALL"}
        assert all(years == [2026] for years in earned.values())
        assert {"key": "VETERAN", "current": 1, "target": 3} in badges["progress"]


@pytest.mark.unit
class TestEdges:
    def test_there_is_no_goat_before_anyone_scores(self):
        data, ana, *_ = build()
        data.matches = []

        assert stats.me(data, ana.id)["athlete"]["goat"] is False
        assert "GOAT" not in [b["key"] for b in stats.badges([data], ana.id)["earned"]]

    def test_survives_a_removed_modality(self):
        data, ana, *_ = build()
        data.modalities = {}

        assert stats.me(data, ana.id)["athlete"]["modality"] == "Modalidade"
        assert stats.team(data, next(iter(data.teams)))["modality"] == "Modalidade"
