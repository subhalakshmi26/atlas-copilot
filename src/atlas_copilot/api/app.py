
"""FastAPI application exposing the Atlas Copilot service."""

from fastapi import FastAPI, HTTPException, Query, status

from atlas_copilot.api.contracts import (
    DocumentResponse,
    DocumentsResponse,
    HealthResponse,
    IngestRequest,
    IngestResponse,
)
from atlas_copilot.api.service import IngestionService


def create_app(service: IngestionService | None = None) -> FastAPI:
    """Create an API application with injectable service dependencies."""

    application = FastAPI(
        title="Atlas Copilot API",
        description=(
            "Asynchronous HTTP service for ingesting and browsing "
            "normalized support and knowledge records."
        ),
        version="0.1.0",
        openapi_url="/openapi.json",
        docs_url="/docs",
        redoc_url="/redoc",
    )

    application.state.ingestion_service = (
        service if service is not None else IngestionService()
    )

    @application.get(
        "/health",
        response_model=HealthResponse,
        tags=["system"],
        summary="Check service health",
    )
    async def health() -> HealthResponse:
        return HealthResponse(
            status="ok",
            service="atlas-copilot",
            version="0.1.0",
        )

    @application.post(
        "/ingest",
        response_model=IngestResponse,
        tags=["ingestion"],
        summary="Ingest configured local sources",
    )
    async def ingest(request: IngestRequest) -> IngestResponse:
        if not request.markdown_directory and not request.csv_file:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
                detail="Provide markdown_directory or csv_file.",
            )

        ingestion_service: IngestionService = (
            application.state.ingestion_service
        )

        try:
            result = await ingestion_service.ingest(
                markdown_directory=request.markdown_directory,
                csv_file=request.csv_file,
            )
        except (OSError, ValueError) as exc:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=str(exc),
            ) from exc

        documents = [
            DocumentResponse(
                record_id=record.record_id,
                record_type=record.record_type,
                title=record.title,
                content=record.content,
                source=record.source,
                metadata=dict(record.metadata),
            )
            for record in result.records
        ]

        return IngestResponse(
            records_ingested=len(documents),
            source_counts=result.source_counts,
            errors=list(result.errors),
            documents=documents,
        )

    @application.get(
        "/documents",
        response_model=DocumentsResponse,
        tags=["documents"],
        summary="List normalized documents and tickets",
    )
    async def documents(
        offset: int = Query(default=0, ge=0),
        limit: int = Query(default=100, ge=1, le=500),
        record_type: str | None = Query(
            default=None,
            pattern="^(document|ticket)$",
        ),
    ) -> DocumentsResponse:
        ingestion_service: IngestionService = (
            application.state.ingestion_service
        )

        total, items = await ingestion_service.list_documents(
            offset=offset,
            limit=limit,
            record_type=record_type,
        )

        return DocumentsResponse(
            total=total,
            offset=offset,
            limit=limit,
            documents=[
                DocumentResponse.model_validate(item) for item in items
            ],
        )

    return application


app = create_app()
