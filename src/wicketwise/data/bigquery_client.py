from __future__ import annotations

from collections.abc import Mapping
from typing import Any, Protocol

from wicketwise.config import Settings


class QueryClient(Protocol):
    """Small query surface used by repositories and fakes."""

    def query(
        self,
        sql: str,
        parameters: Mapping[str, Any] | None = None,
    ) -> list[Mapping[str, Any]]:
        """Run SQL and return row mappings."""


class BigQueryQueryClient:
    """Lazy wrapper around google-cloud-bigquery with simple named parameters."""

    def __init__(self, project: str) -> None:
        from google.cloud import bigquery

        self._bigquery = bigquery
        self._client = bigquery.Client(project=project)

    @classmethod
    def from_settings(cls, settings: Settings) -> BigQueryQueryClient:
        if not settings.google_cloud_project:
            raise RuntimeError("GOOGLE_CLOUD_PROJECT is required for BigQuery access.")
        return cls(project=settings.google_cloud_project)

    def query(
        self,
        sql: str,
        parameters: Mapping[str, Any] | None = None,
    ) -> list[Mapping[str, Any]]:
        job_config = None
        if parameters:
            job_config = self._bigquery.QueryJobConfig(
                query_parameters=[
                    self._bigquery.ScalarQueryParameter(
                        name,
                        _bigquery_scalar_type(value),
                        value,
                    )
                    for name, value in parameters.items()
                ]
            )

        rows = self._client.query(sql, job_config=job_config).result()
        return [_row_to_mapping(row) for row in rows]


def qualified_table(settings: Settings, table_name: str) -> str:
    """Return a fully qualified BigQuery table identifier."""
    if not settings.google_cloud_project:
        raise RuntimeError("GOOGLE_CLOUD_PROJECT is required for BigQuery access.")
    if not settings.bigquery_dataset:
        raise RuntimeError("BIGQUERY_DATASET is required for BigQuery access.")
    return f"`{settings.google_cloud_project}.{settings.bigquery_dataset}.{table_name}`"


def _bigquery_scalar_type(value: Any) -> str:
    if isinstance(value, bool):
        return "BOOL"
    if isinstance(value, int):
        return "INT64"
    if isinstance(value, float):
        return "FLOAT64"
    return "STRING"


def _row_to_mapping(row: Any) -> Mapping[str, Any]:
    if isinstance(row, Mapping):
        return dict(row)
    if hasattr(row, "items"):
        return dict(row.items())
    return dict(row)
