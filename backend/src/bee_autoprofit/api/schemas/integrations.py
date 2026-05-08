from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


class RevendamaisConfigOut(BaseModel):
    xml_url: str
    enabled: bool
    last_sync_at: datetime | None = None


class RevendamaisConfigUpdate(BaseModel):
    xml_url: str | None = Field(default=None, max_length=4096)
    enabled: bool | None = None
    test_fetch: bool = Field(
        default=False,
        description="Se true, faz GET ao XML e valida o parse antes de gravar.",
    )


class RevendamaisTestXmlBody(BaseModel):
    xml_url: str = Field(..., max_length=4096)


class RevendamaisTestXmlOut(BaseModel):
    ok: bool
    vehicles_in_xml: int


class RevendamaisImportBody(BaseModel):
    xml_url: str | None = Field(
        default=None,
        max_length=4096,
        description="Opcional: usa a URL guardada na configuração se omitido.",
    )


class ImportStartedOut(BaseModel):
    import_log_id: UUID
    status: str = "queued"
    job_id: str | None = None


class ImportLogOut(BaseModel):
    id: UUID
    tenant_id: UUID
    import_type: str
    triggered_by: str
    triggered_by_user_id: UUID | None
    started_at: datetime
    completed_at: datetime | None
    status: str
    vehicles_processed: int
    vehicles_created: int
    vehicles_updated: int
    vehicles_skipped: int
    error_message: str | None
    xml_url: str | None

    model_config = ConfigDict(from_attributes=True)
