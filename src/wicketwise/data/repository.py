from __future__ import annotations

from functools import lru_cache

from wicketwise.config import get_settings
from wicketwise.data.bigquery_client import BigQueryQueryClient, QueryClient, qualified_table
from wicketwise.data.schemas import InningsProgressionRow, MatchLibraryRow, MatchSummary


class BigQueryMatchRepository:
    """Repository for curated match data backed by BigQuery logical tables."""

    def __init__(
        self,
        query_client: QueryClient,
        matches_table: str,
        progression_table: str,
    ) -> None:
        self._query_client = query_client
        self._matches_table = matches_table
        self._progression_table = progression_table

    @classmethod
    def from_runtime_settings(cls) -> BigQueryMatchRepository:
        settings = get_settings()
        return cls(
            query_client=BigQueryQueryClient.from_settings(settings),
            matches_table=qualified_table(settings, "matches"),
            progression_table=qualified_table(settings, "innings_progression"),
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
                over,
                runs,
                cumulative,
                wickets,
                run_rate
            FROM {self._progression_table}
            WHERE match_id = @match_id
            ORDER BY innings_number, over
            """,
            {"match_id": match_id},
        )
        progression = [InningsProgressionRow.model_validate(row) for row in rows]
        return sorted(progression, key=lambda row: (row.innings_number, row.over))


@lru_cache
def get_match_repository() -> BigQueryMatchRepository:
    return BigQueryMatchRepository.from_runtime_settings()
