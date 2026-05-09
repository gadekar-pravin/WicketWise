from __future__ import annotations

import os
from functools import lru_cache
from typing import Literal

from pydantic import BaseModel, Field

AnalysisMode = Literal["gemini", "mock"]

DEFAULT_GEMINI_MODEL = "gemini-3.1-flash-lite"


class Settings(BaseModel):
    """Runtime settings for the standalone WicketWise app."""

    host: str = Field(default="0.0.0.0")
    port: int = Field(default=8000)
    analysis_mode: AnalysisMode = Field(default="gemini")
    gemini_api_key: str | None = Field(default=None)
    gemini_model: str = Field(default=DEFAULT_GEMINI_MODEL)
    google_cloud_project: str | None = Field(default=None)
    bigquery_dataset: str | None = Field(default=None)


@lru_cache
def get_settings() -> Settings:
    return Settings(
        host=os.getenv("HOST", "0.0.0.0"),
        port=int(os.getenv("PORT", "8000")),
        analysis_mode=os.getenv("ANALYSIS_MODE", "gemini"),  # type: ignore[arg-type]
        gemini_api_key=os.getenv("GEMINI_API_KEY"),
        gemini_model=os.getenv("GEMINI_MODEL", DEFAULT_GEMINI_MODEL),
        google_cloud_project=os.getenv("GOOGLE_CLOUD_PROJECT"),
        bigquery_dataset=os.getenv("BIGQUERY_DATASET"),
    )
