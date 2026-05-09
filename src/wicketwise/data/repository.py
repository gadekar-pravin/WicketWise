from __future__ import annotations

from functools import lru_cache

from wicketwise.config import get_settings
from wicketwise.data.bigquery_client import BigQueryQueryClient, QueryClient, qualified_table
from wicketwise.data.schemas import (
    BowlingMatchupRow,
    ExtrasSummaryRow,
    InningsProgressionRow,
    MatchLibraryRow,
    MatchSummary,
    PartnershipRow,
    PhasePerformanceRow,
    PivotCandidateRow,
)


class BigQueryMatchRepository:
    """Repository for curated match data backed by BigQuery logical tables."""

    def __init__(
        self,
        query_client: QueryClient,
        matches_table: str,
        progression_table: str,
        phase_stats_table: str,
        partnerships_table: str,
        bowling_matchups_table: str,
        extras_table: str,
        pivot_candidates_table: str,
    ) -> None:
        self._query_client = query_client
        self._matches_table = matches_table
        self._progression_table = progression_table
        self._phase_stats_table = phase_stats_table
        self._partnerships_table = partnerships_table
        self._bowling_matchups_table = bowling_matchups_table
        self._extras_table = extras_table
        self._pivot_candidates_table = pivot_candidates_table

    @classmethod
    def from_runtime_settings(cls) -> BigQueryMatchRepository:
        settings = get_settings()
        return cls(
            query_client=BigQueryQueryClient.from_settings(settings),
            matches_table=qualified_table(settings, "matches"),
            progression_table=qualified_table(settings, "innings_progression"),
            phase_stats_table=qualified_table(settings, "phase_stats"),
            partnerships_table=qualified_table(settings, "partnerships"),
            bowling_matchups_table=qualified_table(settings, "bowling_matchups"),
            extras_table=qualified_table(settings, "extras"),
            pivot_candidates_table=qualified_table(settings, "pivot_candidates"),
        )

    def list_matches(self) -> list[MatchLibraryRow]:
        rows = self._query_client.query(
            f"""
            SELECT
                match_id,
                team_1,
                team_2,
                date,
                venue,
                match_type,
                winner,
                loser,
                winning_margin,
                toss_winner,
                toss_decision,
                player_of_match,
                storyline_tags,
                description
            FROM {self._matches_table}
            ORDER BY date DESC, team_1, team_2
            """
        )
        return [MatchLibraryRow.model_validate(row) for row in rows]

    def get_match_summary(self, match_id: str) -> MatchSummary | None:
        rows = self._query_client.query(
            f"""
            SELECT
                match_id,
                team_1,
                team_2,
                winner,
                loser,
                winning_margin,
                innings_1_total,
                innings_2_total,
                venue,
                date,
                CONCAT(toss_winner, ' chose to ', toss_decision) AS toss,
                player_of_match
            FROM {self._matches_table}
            WHERE match_id = @match_id
            LIMIT 1
            """,
            {"match_id": match_id},
        )
        if not rows:
            return None
        return MatchSummary.model_validate(rows[0])

    def get_match_progression(self, match_id: str) -> list[InningsProgressionRow]:
        rows = self._query_client.query(
            f"""
            SELECT
                match_id,
                innings_number,
                `over`,
                runs,
                cumulative,
                wickets,
                run_rate
            FROM {self._progression_table}
            WHERE match_id = @match_id
            ORDER BY innings_number, `over`
            """,
            {"match_id": match_id},
        )
        progression = [InningsProgressionRow.model_validate(row) for row in rows]
        return sorted(progression, key=lambda row: (row.innings_number, row.over))

    def get_phase_performance(
        self,
        match_id: str,
        innings_number: int,
    ) -> list[PhasePerformanceRow]:
        rows = self._query_client.query(
            f"""
            SELECT
                match_id,
                innings_number,
                phase,
                overs,
                runs,
                wickets,
                run_rate,
                boundaries,
                sixes,
                dot_ball_pct
            FROM {self._phase_stats_table}
            WHERE match_id = @match_id
              AND innings_number = @innings_number
            ORDER BY
                CASE phase
                    WHEN 'powerplay' THEN 1
                    WHEN 'middle' THEN 2
                    WHEN 'death' THEN 3
                    ELSE 99
                END
            """,
            {"match_id": match_id, "innings_number": innings_number},
        )
        return [PhasePerformanceRow.model_validate(row) for row in rows]

    def get_partnerships(
        self,
        match_id: str,
        innings_number: int,
    ) -> list[PartnershipRow]:
        rows = self._query_client.query(
            f"""
            SELECT
                match_id,
                innings_number,
                wicket_number,
                batter_1,
                batter_2,
                runs,
                balls,
                run_rate,
                contribution_pct
            FROM {self._partnerships_table}
            WHERE match_id = @match_id
              AND innings_number = @innings_number
            ORDER BY wicket_number
            """,
            {"match_id": match_id, "innings_number": innings_number},
        )
        return [PartnershipRow.model_validate(row) for row in rows]

    def get_bowling_matchups(
        self,
        match_id: str,
        innings_number: int,
    ) -> list[BowlingMatchupRow]:
        rows = self._query_client.query(
            f"""
            SELECT
                match_id,
                innings_number,
                bowler,
                batter,
                balls,
                runs_conceded,
                wickets,
                dot_balls,
                economy
            FROM {self._bowling_matchups_table}
            WHERE match_id = @match_id
              AND innings_number = @innings_number
            ORDER BY wickets DESC, dot_balls DESC, economy ASC, bowler, batter
            """,
            {"match_id": match_id, "innings_number": innings_number},
        )
        return [BowlingMatchupRow.model_validate(row) for row in rows]

    def get_extras_summary(
        self,
        match_id: str,
        innings_number: int,
    ) -> list[ExtrasSummaryRow]:
        rows = self._query_client.query(
            f"""
            SELECT
                match_id,
                innings_number,
                total_extras,
                wides,
                no_balls,
                byes,
                leg_byes,
                penalty
            FROM {self._extras_table}
            WHERE match_id = @match_id
              AND innings_number = @innings_number
            ORDER BY innings_number
            """,
            {"match_id": match_id, "innings_number": innings_number},
        )
        return [ExtrasSummaryRow.model_validate(row) for row in rows]

    def get_pivot_candidates(self, match_id: str) -> list[PivotCandidateRow]:
        rows = self._query_client.query(
            f"""
            SELECT
                match_id,
                pivot_id,
                over_or_ball,
                innings_number,
                actual_event,
                state_before,
                state_after,
                match_control_swing,
                pivot_severity,
                score_pressure_change,
                why_it_mattered,
                evidence_indicators
            FROM {self._pivot_candidates_table}
            WHERE match_id = @match_id
            ORDER BY pivot_severity DESC, ABS(match_control_swing) DESC, pivot_id
            """,
            {"match_id": match_id},
        )
        return [PivotCandidateRow.model_validate(row) for row in rows]


@lru_cache
def get_match_repository() -> BigQueryMatchRepository:
    return BigQueryMatchRepository.from_runtime_settings()
