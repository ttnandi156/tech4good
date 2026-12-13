from __future__ import annotations

from typing import Optional

from fastapi import FastAPI, HTTPException, Query, status
from fastapi.middleware.cors import CORSMiddleware

from backend.app.models import (
    BulkUploadRequest,
    BulkUploadResponse,
    FilterMetadataResponse,
    Opportunity,
    OpportunityCreate,
    OpportunityListResponse,
    OpportunityUploadResponse,
)
from backend.app.storage import OpportunityRepository


def create_app(repository: Optional[OpportunityRepository] = None) -> FastAPI:
    """Create and configure the Tech4Good FastAPI application."""
    repo = repository or OpportunityRepository()

    application = FastAPI(
        title="Tech4Good Opportunities API",
        description=(
            "API for aggregating, deduplicating, searching, and submitting "
            "undergraduate research opportunities, funding grants, and fellowships."
        ),
        version="0.2.0",
    )

    application.add_middleware(
        CORSMiddleware,
        allow_origins=[
            "http://localhost:3000",
            "http://127.0.0.1:3000",
        ],
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    @application.get("/")
    def root() -> dict[str, object]:
        meta = repo.get_filter_metadata()
        return {
            "status": "ok",
            "service": "Tech4Good Opportunities API",
            "total_opportunities": meta["total"],
        }

    @application.get("/health")
    def health() -> dict[str, str]:
        return {"status": "healthy"}

    @application.get("/opportunities", response_model=OpportunityListResponse)
    def list_opportunities(
        q: Optional[str] = Query(default=None, description="Keyword search query"),
        category: Optional[str] = Query(default=None),
        source_name: Optional[str] = Query(default=None),
        discipline: Optional[str] = Query(default=None),
        undergraduate_only: bool = Query(default=False),
        sort: str = Query(default="deadline", pattern="^(deadline|title|recent)$"),
        limit: int = Query(default=50, ge=1, le=200),
        offset: int = Query(default=0, ge=0),
    ) -> OpportunityListResponse:
        total, items = repo.list_opportunities(
            q=q,
            category=category,
            source_name=source_name,
            discipline=discipline,
            undergraduate_only=undergraduate_only,
            sort=sort,
            limit=limit,
            offset=offset,
        )
        return OpportunityListResponse(
            total=total,
            limit=limit,
            offset=offset,
            items=items,
        )

    @application.get("/opportunities/filters", response_model=FilterMetadataResponse)
    def get_opportunity_filters() -> FilterMetadataResponse:
        meta = repo.get_filter_metadata()
        return FilterMetadataResponse(**meta)

    @application.get("/opportunities/{opportunity_id}", response_model=Opportunity)
    def get_opportunity(opportunity_id: str) -> Opportunity:
        record = repo.get_by_id(opportunity_id)
        if record is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Opportunity '{opportunity_id}' not found.",
            )
        return record

    @application.post(
        "/opportunities",
        response_model=OpportunityUploadResponse,
        status_code=status.HTTP_201_CREATED,
    )
    def create_opportunity(payload: OpportunityCreate) -> OpportunityUploadResponse:
        op_status, record = repo.add_opportunity(payload)
        return OpportunityUploadResponse(status=op_status, opportunity=record)

    @application.post("/opportunities/bulk", response_model=BulkUploadResponse)
    def bulk_upload_opportunities(
        payload: BulkUploadRequest,
    ) -> BulkUploadResponse:
        added, skipped = repo.bulk_upsert(payload.items)
        meta = repo.get_filter_metadata()
        return BulkUploadResponse(
            added=len(added),
            skipped_duplicates=skipped,
            total_stored=int(meta["total"]),
            added_ids=[item.id for item in added],
        )

    return application


app = create_app()
