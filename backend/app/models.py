from __future__ import annotations

from datetime import datetime, timezone
from typing import Optional

from pydantic import BaseModel, Field, field_validator


class OpportunityBase(BaseModel):
    """Core structured fields for an undergraduate research or fellowship opportunity."""

    title: str = Field(..., min_length=3, max_length=240)
    organization: str = Field(..., min_length=2, max_length=200)
    deadline: str = Field(..., min_length=2, max_length=200)
    deadline_iso: Optional[str] = Field(
        default=None,
        description="Optional ISO-8601 date (YYYY-MM-DD) for chronological sorting.",
    )
    eligibility: str = Field(..., min_length=5, max_length=1000)
    undergraduate_eligible: bool = Field(default=True)
    funding_summary: str = Field(..., min_length=3, max_length=600)
    description: str = Field(..., min_length=10, max_length=1500)
    category: str = Field(default="Fellowship", min_length=2, max_length=80)
    disciplines: list[str] = Field(default_factory=list)
    source_name: str = Field(..., min_length=2, max_length=120)
    url: str = Field(..., min_length=8, max_length=500)
    last_verified: Optional[str] = Field(default=None)

    @field_validator("url")
    @classmethod
    def validate_http_url(cls, value: str) -> str:
        cleaned = value.strip()
        if not (cleaned.startswith("https://") or cleaned.startswith("http://")):
            raise ValueError("url must start with http:// or https://")
        return cleaned

    @field_validator("disciplines")
    @classmethod
    def clean_disciplines(cls, items: list[str]) -> list[str]:
        seen: set[str] = set()
        cleaned: list[str] = []
        for item in items:
            normalized = item.strip()
            if normalized and normalized.lower() not in seen:
                seen.add(normalized.lower())
                cleaned.append(normalized)
        return cleaned


class OpportunityCreate(OpportunityBase):
    """Payload for creating or uploading a new opportunity."""

    id: Optional[str] = Field(default=None, max_length=120)
    created_at: Optional[str] = Field(default=None, max_length=64)


class Opportunity(OpportunityBase):
    """Persisted opportunity record returned by the API."""

    id: str
    created_at: str = Field(
        default_factory=lambda: datetime.now(timezone.utc)
        .replace(microsecond=0)
        .isoformat()
        .replace("+00:00", "Z")
    )


class OpportunityListResponse(BaseModel):
    """Paginated response for opportunity queries."""

    total: int
    limit: int
    offset: int
    items: list[Opportunity]


class OpportunityUploadResponse(BaseModel):
    """Result of creating a single opportunity with deduplication."""

    status: str  # "created" | "duplicate"
    opportunity: Opportunity


class BulkUploadRequest(BaseModel):
    """Batch upload payload for scraped or curated opportunities."""

    items: list[OpportunityCreate] = Field(..., min_length=1)


class BulkUploadResponse(BaseModel):
    """Summary of a bulk upload operation."""

    added: int
    skipped_duplicates: int
    total_stored: int
    added_ids: list[str]


class FilterMetadataResponse(BaseModel):
    """Available filter options and counts for the frontend."""

    total: int
    categories: list[str]
    sources: list[str]
    disciplines: list[str]
